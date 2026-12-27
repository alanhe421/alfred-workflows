"""Run the packaged Script Filter with isolated credentials and a simulated HTTP client."""
import json
import os
import plistlib
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile


PACKAGE = Path(__file__).resolve().parents[1] / "Git Code.alfredworkflow"
MOCK = """
const { http } = require('@stacker/alfred-utils');
http.createHttpClient = base => ({
  async get() {
    const cnb = base === 'https://api.cnb.cool';
    const mode = cnb ? process.env.CNB_MODE : process.env.GIT_MODE;
    if (mode === 'network') throw new Error('offline');
    if (mode === 'response') {
      throw Object.assign(new Error(), {response: JSON.parse(process.env.RESPONSE)});
    }
    if (mode === '403') throw Object.assign(new Error(), {response: {status: 403}});
    const repo = cnb
      ? {path: 'team/studio', web_url: 'https://cnb.cool/team/studio'}
      : {name_with_namespace: 'Studio tools', web_url: 'https://git.example/tools'};
    return {data: [repo]};
  }
});
"""


class ResultIconTest(unittest.TestCase):
    def test_mixed_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            with zipfile.ZipFile(PACKAGE) as archive:
                archive.extractall(directory)
            Path(directory, "mock.js").write_text(MOCK)
            for mode, suffix, git_mode in [
                ("ok", "", "403"), ("403", "", "ok"),
                ("network", "", "ok"), ("ok", "/invalid", "ok"),
            ]:
                with self.subTest(mode=mode, suffix=suffix, git_mode=git_mode):
                    env = dict(PATH=os.environ["PATH"], HOME=directory,
                               base_url_1="https://git.example", access_token_1="mock",
                               base_url_2="https://cnb.cool" + suffix, access_token_2="mock",
                               CNB_MODE=mode, GIT_MODE=git_mode)
                    output = subprocess.check_output(
                        ["node", "-r", "./mock", "index.js", "studio"], cwd=directory, env=env)
                    rows = {row["title"]: row for row in json.loads(output)["items"]}
                    cnb_title = "team/studio" if mode == "ok" and not suffix else "cnb.cool"
                    self.assertEqual(rows[cnb_title]["icon"]["path"], "icon/cnb.png")
                    if mode == "403":
                        self.assertEqual(rows[cnb_title]["subtitle"], "Search failed (HTTP 403)")
                    if git_mode == "403":
                        self.assertEqual(rows["git.example"]["icon"]["path"], "icon/icon-error.png")
                    else:
                        self.assertEqual(rows["Studio tools"]["icon"]["path"], "icon/icon-theme2.png")

    def test_permission_action(self):
        setting = "https://cnb.cool/profile/token"
        prefix = "The token's authorization scope does not match this request. Missing required scopes: "
        with tempfile.TemporaryDirectory() as directory:
            with zipfile.ZipFile(PACKAGE) as archive:
                archive.extractall(directory)
                plist = plistlib.loads(archive.read("info.plist"))
            objects = {obj["uid"]: obj for obj in plist["objects"]}
            entry = next(obj for obj in objects.values() if obj["config"].get("keyword") == "gc")
            edges = {e["modifiers"]: objects[e["destinationuid"]] for e in plist["connections"][entry["uid"]]}
            self.assertEqual(edges[0]["type"], "alfred.workflow.action.openurl")
            self.assertEqual(edges[0]["config"]["url"], "{query}")
            self.assertEqual(set(edges), {0, 262144, 524288, 1048576})
            Path(directory, "mock.js").write_text(MOCK)
            groups = ["account-engage:r", "repo-basic-info:r", "group-resource:r"]
            for status, data, scopes in [
                (403, {"errcode": 10023, "errmsg": prefix + groups[0]}, groups[:1]),
                (403, {"errcode": 10023, "errmsg": prefix + ", ".join(groups)}, groups),
                (403, {"errcode": 10023, "errmsg": prefix + "https://untrusted.example"}, []),
                (403, {"errcode": 42, "errmsg": prefix + groups[0]}, []),
                (403, {"errmsg": "IP address not allowed"}, []),
                (403, {"errmsg": {"malformed": True}}, []),
                (401, {"errcode": 10023, "errmsg": prefix + groups[0]}, []),
                (200, None, []),
            ]:
                with self.subTest(status=status, data=data):
                    env = dict(PATH=os.environ["PATH"], HOME=directory, base_url_1="https://git.example",
                               access_token_1="mock", base_url_2="https://cnb.cool", access_token_2="mock",
                               score_2="100", CNB_MODE="ok" if status == 200 else "response",
                               RESPONSE=json.dumps({"status": status, "data": data}))
                    rows = json.loads(subprocess.check_output(
                        ["node", "-r", "./mock", "index.js", "studio"], cwd=directory, env=env))["items"]
                    row = next(r for r in rows if r["icon"]["path"] == "icon/cnb.png")
                    if status == 200:
                        self.assertEqual(row["arg"], "https://cnb.cool/team/studio")
                        self.assertFalse(any(r.get("arg") == setting for r in rows))
                    elif scopes:
                        self.assertIs(row["valid"], True)
                        self.assertEqual(row["arg"], setting)
                        self.assertIs(row, rows[-1])
                        summary = scopes[0] + (" 等 3 项" if len(scopes) == 3 else " ")
                        self.assertEqual(row["subtitle"], "缺少 " + summary + "权限 · 回车打开令牌设置")
                        self.assertEqual(row["text"]["copy"], row["text"]["largetype"])
                        for value in ["403", *scopes]:
                            self.assertIn(value, row["text"]["copy"])
                        for modifier in ["ctrl", "alt", "cmd"]:
                            self.assertIs(row["mods"][modifier]["valid"], False)
                    else:
                        self.assertIs(row["valid"], False)
                        self.assertNotIn("arg", row)
                        self.assertNotIn("untrusted", json.dumps(row))
                        self.assertIn(str(status), row["subtitle"])


if __name__ == "__main__":
    unittest.main()
