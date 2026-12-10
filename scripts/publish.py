"""Publish the validated static atlas to the signed-in user's GitHub Pages site."""
import argparse
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import time
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SLUG = "midway-of-madness-atlas-zh"
SITE_PATHS = [
    ".gitignore", ".nojekyll", "README.md", "index.html", "app.js", "catalog.js",
    "profiles.js", "teams.js", "world.js", "battle.js", "style.css", "teams.css", "assets", "data", "scripts",
]

def run(*cmd, capture=False, check=True):
    if cmd[0] == "git":
        cmd = ("git", "-c", "safe.directory="+ROOT.as_posix(), *cmd[1:])
    result = subprocess.run(cmd, cwd=ROOT, capture_output=capture, text=True,
                            encoding="utf-8", errors="replace")
    if check and result.returncode:
        raise RuntimeError((result.stderr or result.stdout or f"命令退出码 {result.returncode}").strip())
    return result

def commit_files():
    if not (ROOT/".git").exists():
        run("git", "init", "-b", "main")
    branch = run("git", "branch", "--show-current", capture=True).stdout.strip()
    if branch != "main":
        raise RuntimeError(f"当前位于分支 {branch}。本项目的发布分支为 main。")
    run("git", "add", "--", *SITE_PATHS)
    if run("git", "diff", "--cached", "--quiet", check=False).returncode:
        run("git", "-c", "user.name=迷乱奇境图鉴", "-c", "user.email=atlas@users.noreply.github.com",
            "commit", "--only", "-m", "Update the Chinese Midway of Madness atlas", "--", *SITE_PATHS)

def publish(login):
    portable = ROOT / ".cache" / "gh.exe"
    gh = shutil.which("gh") or (str(portable) if portable.is_file() else "")
    if not gh:
        raise RuntimeError("请先安装 GitHub CLI（https://cli.github.com），再运行此脚本。")
    if run(gh, "auth", "status", "--hostname", "github.com", capture=True, check=False).returncode:
        if not login:
            raise RuntimeError("GitHub 尚未登录。运行 python scripts/publish.py --login 并在 GitHub 完成账号授权。")
        run(gh, "auth", "login", "--hostname", "github.com", "--git-protocol", "https", "--web")
    owner = run(gh, "api", "user", "--jq", ".login", capture=True).stdout.strip()
    target = f"{owner}/{SLUG}"
    origin = run("git", "remote", "get-url", "origin", capture=True, check=False)
    if origin.returncode == 0:
        url = origin.stdout.strip()
        prefix = "https://github.com/"
        if not url.lower().startswith((prefix+owner+"/").lower()):
            raise RuntimeError("现有 origin 不属于当前账号。请核对 GitHub 登录账号与仓库地址。")
        target = url[len(prefix):].removesuffix(".git")
    else:
        for suffix in ("", "-7022", "-guide"):
            target = f"{owner}/{SLUG}{suffix}"
            probe = run(gh, "api", f"repos/{target}", capture=True, check=False)
            if probe.returncode:
                if "404" not in (probe.stderr+probe.stdout):
                    raise RuntimeError(probe.stderr or probe.stdout)
                break
        else:
            raise RuntimeError("候选仓库名均已被使用。请提供一个新的空仓库地址。")
        run(gh, "repo", "create", target, "--public", "--description", "Dota 2 迷乱奇境中文图鉴 · 英雄、古董、阵容与车队成就")
        run("git", "remote", "add", "origin", f"https://github.com/{target}.git")
    helper = "!" + shlex.quote(Path(gh).as_posix()) + " auth git-credential"
    run("git", "-c", "credential.helper=", "-c", "credential.helper="+helper, "push", "-u", "origin", "main")
    endpoint = "repos/"+target+"/pages"
    page = run(gh, "api", endpoint, capture=True, check=False)
    if page.returncode and "404" not in (page.stderr+page.stdout):
        raise RuntimeError(page.stderr or page.stdout)
    if page.returncode:
        run(gh, "api", "-X", "POST", endpoint, "-f", "source[branch]=main", "-f", "source[path]=/", capture=True)
    else:
        spec=json.loads(page.stdout)
        if spec.get("build_type")!="legacy" or spec.get("source")!={"branch":"main","path":"/"}:
            run(gh,"api","-X","PUT",endpoint,"-f","build_type=legacy","-f","source[branch]=main","-f","source[path]=/",capture=True)
    page_url = json.loads(run(gh,"api",endpoint,capture=True).stdout)["html_url"].rstrip("/")+"/"
    revision = run("git","rev-parse","HEAD",capture=True).stdout.strip()
    print(f"等待 GitHub Pages 发布 {revision[:8]} 到 {page_url}",flush=True)
    for _ in range(90):
        build = run(gh,"api",endpoint+"/builds/latest",capture=True,check=False)
        info=json.loads(build.stdout) if build.returncode==0 else {}
        if info.get("commit")==revision:
            if info.get("status")=="errored":
                raise RuntimeError(str(info.get("error")))
            if info.get("status")=="built":
                try:
                    with urlopen(Request(page_url+"?rev="+revision,headers={"Cache-Control":"no-cache"}), timeout=15) as res:
                        assert "迷乱奇境图鉴" in res.read().decode("utf-8")
                    with urlopen(page_url+"data/atlas.js?rev="+revision, timeout=20) as res:
                        assert res.read(32).startswith(b"window.ATLAS=")
                    print(page_url,flush=True)
                    return
                except (OSError,AssertionError):
                    pass
        time.sleep(5)
    raise RuntimeError("仍未确认本次版本已上线，请查看仓库的 Pages 部署记录。")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--login",action="store_true",help="未登录时启动 GitHub 官方设备授权")
    parser.add_argument("--prepare",action="store_true",help="只验证并在本地提交")
    args=parser.parse_args()
    try:
        run(sys.executable,"scripts/build.py")
        run(sys.executable,"scripts/stats_collect.py","--check")
        commit_files()
        if not args.prepare:
            publish(args.login)
    except (RuntimeError,OSError) as exc:
        sys.exit(str(exc))
