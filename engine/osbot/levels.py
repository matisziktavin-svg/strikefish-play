import torch
FIRST, STEP, TOP = (100.0, 350.0, 10)
XP = dict(goal=80.0, assist=40.0, barrier=30.0, barrier_assist=30.0, ko=60.0, save=10.0, orb=15.0, hit=3.0, redirect=5.0)
KO_RATIO, KO_ASSIST_RATIO = (0.4, 0.2)
REDIRECT_COS = 0.70711
XP_PACE = True
PVP_CHARGES, PVP_EVERY = (4, 3.0)
PVP_TIMER_PHASE = 0.0
RANKED_REWARDS = dict(LevelsToGiveForScoring=80, LevelsToGiveForScoringWithAssist=80, LevelsToGiveForAssistingScore=40, LevelsToGiveForDestroyingBreakoutTerrain=30, LevelsToGiveForDestroyingBreakoutTerrainWithAssist=30, LevelsToGiveForAssistingDestroyingBreakoutTerrain=30, LevelsToGiveEachRockSpawn=0, LevelsToGiveForKnockingOut=60, LevelsRatioToGiveForKnockingOut=0.4, LevelsToGiveForKnockingOutAssist=30, LevelsToGiveForRockRedirect=5, LevelsToGiveForRockClearance=10, LevelsToGiveForRockHitIntoGoalArea=5, LevelsToGiveRockInPlayTick=0, LevelsRatioToGiveForAssistingKnockingOut=0.2)
ASSIST_WINDOW = 5.0
BONUS = {'Juliette': 425.0, 'Dubu': 500.0, 'Estelle': 250.0, 'Kai': 250.0, 'X': 500.0, 'Luna': 250.0, 'Rasmus': 375.0, 'Era': 425.0, 'Asher': 500.0, 'Octavia': 200.0, 'Drekar': 250.0, 'Aimi': 375.0}

def level(xp):
    return (1 + (xp >= FIRST).float() + ((xp - FIRST).clamp(min=0) / STEP).floor()).clamp(max=TOP)

class Levels:

    def apply_levels(self, heal=True):
        s, p = (self.s, self.p)
        new = self.base_stagger + self.lvl_bonus * (level(s['xp']) - 1) / (TOP - 1)
        if heal:
            s['stagger'] = s['stagger'] + (new - p['stagger']).clamp(min=0)
        p['stagger'] = new
        s['stagger'] = torch.minimum(s['stagger'], new)

    def draw_xp(self, n, rounds=None):
        u = lambda *shape: torch.rand(n, *shape, device=self.device, generator=self.gen)
        rounds = (u(1) * (21 if XP_PACE else 11)).floor() if rounds is None else rounds
        return rounds * (105 + 140 * u(self.P) if XP_PACE else 40 + 100 * u(self.P))

    def special_unlocked(self):
        return level(self.s['xp']) >= 2

    def track_touch(self, touched):
        s, dt = (self.s, self.c.dt)
        s['tct'] = s['tct'] + dt
        s['tcpt'] = s['tcpt'] + dt
        anyt = touched.any(1)
        who = touched.float().argmax(1) + 1
        last = s['tcw']
        changed = anyt & (who != last)
        same = (last > 0) & (self.tm[(who - 1).clamp(min=0)] == self.tm[(last - 1).clamp(min=0)])
        s['tcp'] = torch.where(changed, torch.where(same, last, torch.zeros_like(last)), s['tcp'])
        s['tcpt'] = torch.where(changed, torch.where(same, s['tct'], torch.full_like(s['tct'], 99.0)), s['tcpt'])
        s['tcw'] = torch.where(anyt, who, last)
        s['tct'] = torch.where(anyt, torch.zeros_like(s['tct']), s['tct'])

    def pay_xp(self, who1, amount):
        idx = (who1 - 1).clamp(min=0)
        amt = torch.where(who1 > 0, amount, torch.zeros_like(amount))
        self.s['xp'] = self.s['xp'].scatter_add(1, idx[:, None], amt[:, None])

    def award_team_xp(self, team, hit, scorer_xp, assist_xp):
        s = self.s
        mine = lambda who1: (who1 > 0) & (self.tm[(who1 - 1).clamp(min=0)] == team)
        first = hit & mine(s['tcw'])
        self.pay_xp(torch.where(first, s['tcw'], torch.zeros_like(s['tcw'])), torch.full_like(s['tct'], scorer_xp))
        second = first & mine(s['tcp']) & (s['tcpt'] < ASSIST_WINDOW)
        self.pay_xp(torch.where(second, s['tcp'], torch.zeros_like(s['tcp'])), torch.full_like(s['tct'], assist_xp))

    def award_round_xp(self, goal, broken):
        for team, g in ((0, goal > 0), (1, goal < 0)):
            self.award_team_xp(team, g, XP['goal'], XP['assist'])
            self.award_team_xp(team, broken[:, 1 - team] > 0, XP['barrier'], XP['barrier_assist'])

    def xp_saves(self, touched, threat):
        self.s['xp'] = self.s['xp'] + XP['save'] * (touched & threat).float()

    def xp_ko(self, ko):
        s = self.s
        lead = (s['xp'] - s['xp'].gather(1, s['hitby'])).clamp(min=0)
        pay = XP['ko'] + (KO_RATIO * lead + 0.001).floor() if XP_PACE else torch.full_like(lead, XP['ko'])
        s['xp'] = s['xp'].scatter_add(1, s['hitby'], pay * ko)

    def xp_core(self, touched, v_old, v_new):
        if not XP_PACE:
            return torch.zeros_like(touched)
        cos = (v_old * v_new).sum(-1) / (v_old.norm(dim=-1) * v_new.norm(dim=-1)).clamp(min=1e-06)
        turned = (v_old.norm(dim=-1) < 1.0) | (cos <= REDIRECT_COS)
        self.s['xp'] = self.s['xp'] + XP['redirect'] * (touched & turned[:, None]).float()
        return touched

    def xp_hits(self, dealt):
        s = self.s
        if self.pvp_timer:
            t0 = s['time'] - PVP_TIMER_PHASE
            fire = (torch.floor((t0 + self.c.dt) / PVP_EVERY + 0.0001) > torch.floor(t0 / PVP_EVERY + 0.0001)).float()[:, None]
            s['pvp'] = torch.where(s['pvp'] < PVP_CHARGES, s['pvp'] + fire, s['pvp'])
        else:
            s['pvp'] = (s['pvp'] + self.c.dt / PVP_EVERY).clamp(max=PVP_CHARGES)
        got = torch.minimum(dealt.float(), s['pvp'].floor())
        s['pvp'] = s['pvp'] - got
        s['xp'] = s['xp'] + XP['hit'] * got
