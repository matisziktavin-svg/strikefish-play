<p align="center"><img src="logo.png" width="200" alt="A fish with an Omega Strikers core for a head"></p>

# Strikefish Play

Play Omega Strikers with two bots on your team, against three bots. The bots taught themselves the game by playing it against each other. You pick your striker and position, and you can record the match.

**Offline practice only.** The app works in the game's local practice mode and does nothing in online matches. Please keep it that way.

## Setup

You need Windows and the Steam version of Omega Strikers. Set-up takes a few minutes and is done once.

1. Go to [Releases](../../releases/latest) and download **`Strikefish-Play-1.4.2.zip`** (about 190 MB). Not "Source code": that is not the app.
2. Right-click the zip, choose **Extract All**, and put the folder where you like. Do not start the app from inside the zip.
3. Close Omega Strikers if it is open.
4. Open the folder and start **`Strikefish Play.exe`**.
   If Windows says "Windows protected your PC", choose **More info**, then **Run anyway**. It says so because the app is not signed.
5. Press **PLAY**. The app sets up the game, starts it through Steam and opens the menu by itself. This can take a minute or two the first time.

## Play

1. In the game, choose your striker, your position and whether to record the match.
2. Press **START MATCH**.
3. **F8** leaves a match and brings the menu back.
4. When you are done, close the game and leave the app open until it says **Ready**. By then everything it added to the game's folder is out again, and you can play online as usual.

Right now you can play Luna, Juliette, Estelle or Dubu, in any position, in Ahten City. The bots have not trained every striker in every position, so an unusual pick can leave your team a bit confused.

**Update bot** gets the newest bot. New ones come out from time to time.

When there is a new version of the app itself, a button **Update the app** appears when you start it. It downloads the new version and restarts by itself; your bots, settings and recordings stay. Versions before 1.4 do not find it by themselves: get the newest one from [Releases](../../releases/latest) once.

## If something goes wrong

- **"Omega Strikers was not found"**: click **Game folder** and choose the folder the game is in. In Steam: right-click the game, **Manage**, **Browse local files**.
- **You have other mods**: that is fine. Mods with their own mod loader are off while you play here: the app moves them into the folder `Your mods (Strikefish Play puts them back)` beside the game's program, and puts them back when the game is closed. So leave the app open until it says **Ready**; if it was closed too early, start it again with the game closed.
- **"Omega Strikers was updated, and this version of the app does not work with it yet"**: ask for an update in the [Discord server](https://discord.gg/SfvtpQkm2z). When it is out, the app offers it the next time you start it.
- **OmegaPractice could not be downloaded**: the app gets it from its author's page the first time you play. Check your internet; the message also says how to do it by hand.
- **Your antivirus complains**: it may, because the app loads a mod into the game. The code is on this page if you want to look at it.
- **The app or the PC crashed**: start the app again with the game closed. It takes its files out by itself, or click **Remove from game**.
- **Anything else**: ask in the [Discord server](https://discord.gg/SfvtpQkm2z).

To uninstall, click **Remove from game**, then delete the app's folder. It keeps its bots in `%LOCALAPPDATA%\StrikefishPlay` and your recordings in `Documents\Strikefish Play`; delete those too if you do not want them.

## Recordings

Recording is off unless you turn it on. A recorded match is one small file with what happened on the field: strikers, positions, abilities, the core and the score. It has no names or accounts in it. **My recordings** opens the folder.

Recordings help the bots learn how people play. To share yours, post the files in the [Discord server](https://discord.gg/SfvtpQkm2z). It is also the place for questions and problems.

## Credit

Made by Tavin Matiszik. You may use, change and share this (see [LICENSE](LICENSE)); if you do, please credit me by name.

Built on [OmegaPractice](https://github.com/oyu456sb/OmegaPractice) by oyu456sb and on [UE4SS](https://github.com/UE4SS-RE/RE-UE4SS). OmegaPractice is not part of this download.

Omega Strikers belongs to Odyssey Interactive. This is a fan project and not made by them.
