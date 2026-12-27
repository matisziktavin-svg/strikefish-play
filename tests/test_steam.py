from osbotplay import steam


def library(root, apps, installed=None):
    """A Steam library folder that says it holds `apps`; `installed`: the game's folder name, really there."""
    (root / "steamapps/common").mkdir(parents=True)
    if installed:
        (root / f"steamapps/appmanifest_{steam.APP_ID}.acf").write_text(f'"AppState"\n{{\n\t"appid"\t\t"{steam.APP_ID}"\n\t"installdir"\t\t"{installed}"\n}}\n')
        exe = root / "steamapps/common" / installed / steam.EXE
        exe.parent.mkdir(parents=True)
        exe.touch()


def listing(root, *folders):
    rows = "".join('\t"%d"\n\t{\n\t\t"path"\t\t"%s"\n\t}\n' % (i, str(f).replace("\\", "\\\\")) for i, f in enumerate(folders))
    (root / "steamapps/libraryfolders.vdf").write_text('"libraryfolders"\n{\n' + rows + "}\n", encoding="utf-8")


def test_game_in_a_second_library(tmp_path):
    a, b = tmp_path / "Steam", tmp_path / "Games é"
    library(a, []); library(b, [], "OmegaStrikers"); listing(a, a, b)
    assert steam.find_game(a) == b / "steamapps/common/OmegaStrikers"


def test_not_installed_or_no_steam(tmp_path):
    a = tmp_path / "Steam"
    library(a, []); listing(a, a, tmp_path / "unplugged drive")
    assert steam.find_game(a) is None
    assert steam.find_game(tmp_path / "nothing here") is None


def test_uninstalled_but_manifest_left(tmp_path):
    a = tmp_path / "Steam"
    library(a, [], "OmegaStrikers"); listing(a, a)
    (a / "steamapps/common/OmegaStrikers" / steam.EXE).unlink()
    assert steam.find_game(a) is None


def test_a_folder_picked_by_hand(tmp_path):
    a = tmp_path / "Steam"
    library(a, [], "OmegaStrikers")
    game = a / "steamapps/common/OmegaStrikers"
    assert steam.as_game(game) == game
    assert steam.as_game((game / steam.EXE).parent) == game          # one of its inner folders is fine too
    assert steam.as_game(tmp_path) is None
