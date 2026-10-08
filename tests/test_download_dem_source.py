import os
import shlex
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "download_dem_source.sh"


def bash_path(path: Path) -> str:
    text = path.resolve().as_posix()
    if len(text) >= 3 and text[1:3] == ":/":
        return f"/mnt/{text[0].lower()}{text[2:]}"
    return text


def write_mock_aws(bin_dir: Path, body: str) -> Path:
    aws = bin_dir / "aws"
    with aws.open("w", encoding="utf-8", newline="\n") as f:
        f.write(body.replace("\r\n", "\n").replace("\r", "\n"))
    aws.chmod(0o755)
    return aws


class DownloadDemSourceTests(unittest.TestCase):
    def run_download(self, tmp_path, mock_body):
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        write_mock_aws(bin_dir, mock_body)
        dest = tmp_path / "src.tif"
        log = tmp_path / "aws.log"
        env = os.environ.copy()
        env["PATH"] = f"{bash_path(bin_dir)}:{env['PATH']}"
        command = " ".join([
            f"AWS_BIN={shlex.quote(bash_path(bin_dir / 'aws'))}",
            f"AWS_MOCK_LOG={shlex.quote(bash_path(log))}",
            shlex.quote(bash_path(SCRIPT)),
            shlex.quote(bash_path(dest)),
            shlex.quote("copernicus-dem-30m"),
            shlex.quote("Copernicus_DSM_COG_10_N41_00_E044_00_DEM/Copernicus_DSM_COG_10_N41_00_E044_00_DEM.tif"),
            shlex.quote("copernicus-dem-90m"),
            shlex.quote("Copernicus_DSM_COG_30_N41_00_E044_00_DEM/Copernicus_DSM_COG_30_N41_00_E044_00_DEM.tif"),
        ])
        result = subprocess.run(
            ["bash", "-c", command],
            text=True,
            capture_output=True,
            env=env,
        )
        return result, dest, log

    def test_falls_back_to_90m_only_after_confirmed_missing_30m(self):
        mock = r'''#!/usr/bin/env bash
set -euo pipefail
printf '%s\n' "$*" >> "$AWS_MOCK_LOG"
if [[ "$*" == *copernicus-dem-30m* ]]; then
  echo "fatal error: An error occurred (404) when calling the HeadObject operation: Key does not exist" >&2
  exit 1
fi
printf 'fake tif' > "${@: -1}"
'''

        with tempfile.TemporaryDirectory() as td:
            result, dest, log = self.run_download(Path(td), mock)

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(dest.read_text(encoding="utf-8"), "fake tif")
            self.assertEqual(log.read_text(encoding="utf-8").splitlines(), [
                "s3 cp --no-sign-request --region eu-central-1 --cli-read-timeout 30 --cli-connect-timeout 10 s3://copernicus-dem-30m/Copernicus_DSM_COG_10_N41_00_E044_00_DEM/Copernicus_DSM_COG_10_N41_00_E044_00_DEM.tif " + bash_path(dest),
                "s3 cp --no-sign-request --region eu-central-1 --cli-read-timeout 30 --cli-connect-timeout 10 s3://copernicus-dem-90m/Copernicus_DSM_COG_30_N41_00_E044_00_DEM/Copernicus_DSM_COG_30_N41_00_E044_00_DEM.tif " + bash_path(dest),
            ])
            self.assertIn("falling back", result.stderr)

    def test_does_not_fallback_on_transient_30m_failure(self):
        mock = r'''#!/usr/bin/env bash
set -euo pipefail
printf '%s\n' "$*" >> "$AWS_MOCK_LOG"
echo "fatal error: endpoint connection timed out" >&2
exit 1
'''

        with tempfile.TemporaryDirectory() as td:
            result, dest, log = self.run_download(Path(td), mock)

            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(dest.exists())
            calls = log.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(calls), 1)
            self.assertIn("copernicus-dem-30m", calls[0])
            self.assertNotIn("copernicus-dem-90m", log.read_text(encoding="utf-8"))
            self.assertIn("endpoint connection timed out", result.stderr)


if __name__ == "__main__":
    unittest.main()
