"""Run the packaged Script Filter with isolated credentials and a simulated HTTP client."""
import json
import os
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


if __name__ == "__main__":
    unittest.main()
