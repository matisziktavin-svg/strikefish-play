import torch
from torch import nn
from .env import ENV_OBS
from .sim import N_ABILITY, N_AIM, N_MOVE, OBS_DIM
SPLIT = (N_MOVE, N_AIM, N_ABILITY)

def mlp(out, width):
    layers, d = ([], ENV_OBS)
    for _ in range(3):
        layers += [nn.Linear(d, width), nn.LayerNorm(width), nn.SiLU()]
        d = width
    last = nn.Linear(d, out)
    nn.init.orthogonal_(last.weight, 0.01)
    nn.init.zeros_(last.bias)
    return nn.Sequential(*layers, last)

def aimed(a):
    return (a[..., 2] > 0) & (a[..., 2] != 4)

def load_policy(path, device='cuda'):
    state = torch.load(path, map_location=device, weights_only=True)
    for k in ('actor.0.weight', 'critic.0.weight'):
        w = state[k]
        if w.shape[1] == ENV_OBS - 1:
            state[k] = torch.cat([w[:, :OBS_DIM - 1], w.new_zeros(len(w), 1), w[:, OBS_DIM - 1:]], 1)
    net = Policy().to(device)
    net.load_state_dict(state)
    return net

class Policy(nn.Module):

    def __init__(self, width=384):
        super().__init__()
        self.actor, self.critic = (mlp(sum(SPLIT), width), mlp(1, width))

    def logps(self, obs, mask):
        move, aim, ab = self.actor(obs).split(SPLIT, -1)
        ab = ab.masked_fill(~mask, -1000000000.0)
        return [x.log_softmax(-1) for x in (move, aim, ab)]

    def act(self, obs, mask, greedy=False):
        lps = self.logps(obs, mask)
        if greedy:
            a = [lp.argmax(-1) for lp in lps]
        else:
            a = [(lp - torch.log(-torch.log(torch.rand_like(lp).clamp(1e-09, 1 - 1e-07)))).argmax(-1) for lp in lps]
        a = torch.stack(a, -1)
        a[..., 1] = a[..., 1] * aimed(a)
        return (a, self.joint(lps, a))

    @staticmethod
    def joint(lps, a):
        move, aim, ab = (lp.gather(-1, a[..., i:i + 1]).squeeze(-1) for i, lp in enumerate(lps))
        return move + aim * aimed(a) + ab

    @staticmethod
    def entropy(lps):
        move, aim, ab = (-(lp.exp() * lp).sum(-1) for lp in lps)
        p = lps[2].exp()
        return move + aim * (p[..., 1:4].sum(-1) + p[..., 5]) + ab

    def value(self, obs):
        return self.critic(obs).squeeze(-1)
