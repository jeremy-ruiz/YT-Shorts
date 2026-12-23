"""Publish one approved episode to every platform that is set up.

Usage: python -m agents.publish.run episodes/ep03.json final.mp4 [youtube,instagram,...]
Prints a Markdown summary (for the approval issue). A platform without secrets is skipped, not failed.
"""
import importlib
import sys
import traceback

from agents import common
from agents.publish.common import RetryLater, SkipPlatform


def main():
    ep_path, video = sys.argv[1:3]
    platforms = sys.argv[3].split(",") if len(sys.argv) > 3 else common.CONFIG["platforms"]
    lines, failed = [], False
    for name in platforms:
        try:
            url = importlib.import_module(f"agents.publish.{name}").publish(ep_path, video)
            lines.append(f"- ✅ **{name}**: {url}")
        except RetryLater as e:
            lines.append(f"- ⏳ **{name}**: {e} – wird automatisch stündlich nochmal versucht")
            with open("/tmp/retry_platforms", "a") as f:
                f.write(name + "\n")
        except SkipPlatform as e:
            lines.append(f"- ⏭️ **{name}**: nicht eingerichtet ({e})")
        except Exception as e:  # noqa: BLE001 - one platform failing must not stop the others
            traceback.print_exc()
            lines.append(f"- ❌ **{name}**: {type(e).__name__}: {str(e)[:300]}")
            failed = True
    lines.append("- ✋ **Snapchat**: keine offene Schnittstelle – Video oben herunterladen und in der "
                 "Snapchat-App unter Spotlight posten.")
    print("\n".join(lines))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
