# -*- coding: utf-8 -*-
"""عونُ مِجَسّ الشبكة الحيّ [NET-PROBE]، يستدعيه tests/runtime/network.live.mjs:

    python tests/runtime/net/helpers.py network         ⇐ network.json مُصيَّرَ الرموز (JSON على stdout)
    python tests/runtime/net/helpers.py vsix <dir> <out> ⇐ يحزم امتدادَ المِجَسّ VSIX يثبّته التطبيقُ كامتدادٍ عاديّ

لماذا VSIX لا ‎--extensionDevelopmentPath: في وضع تطوير الامتدادات يُطفئ VS Code التوصياتِ
(‏extensionRecommendationsService.ts: ‏`!isExtensionDevelopment`)، وهي تسأل معرضَ الامتدادات — فيغيب عن القياس اتّصالٌ
يقع للمستخدم."""
import json
import os
import pathlib
import sys
import zipfile

ROOT = next((str(p) for p in pathlib.Path(__file__).resolve().parents if (p / "upstream.json").is_file()), None) \
    or sys.exit("upstream.json غير موجود فوق " + __file__)
sys.path.insert(0, os.path.join(ROOT, "build", "lib"))

CONTENT_TYPES = (
    '<?xml version="1.0" encoding="utf-8"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension=".json" ContentType="application/json"/>'
    '<Default Extension=".js" ContentType="application/javascript"/>'
    '<Default Extension=".vsixmanifest" ContentType="text/xml"/>'
    '</Types>')


def manifest(pkg):
    return (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">'
        '<Metadata><Identity Language="en-US" Id="{name}" Version="{version}" Publisher="{publisher}"/>'
        '<DisplayName>{name}</DisplayName><Description xml:space="preserve">{name}</Description>'
        '<Properties><Property Id="Microsoft.VisualStudio.Code.Engine" Value="{engine}"/></Properties></Metadata>'
        '<Installation><InstallationTarget Id="Microsoft.VisualStudio.Code"/></Installation><Dependencies/>'
        '<Assets><Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/>'
        '</Assets></PackageManifest>').format(engine=pkg["engines"]["vscode"], **pkg)


def vsix(src, out):
    with open(os.path.join(src, "package.json"), encoding="utf-8") as f:
        pkg = json.load(f)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("extension.vsixmanifest", manifest(pkg))
        for name in sorted(os.listdir(src)):
            z.write(os.path.join(src, name), "extension/" + name)


def main(argv):
    if argv[:1] == ["network"]:
        import urls
        data = urls.load_json(os.path.join(ROOT, "network.json"))
        sys.stdout.write(json.dumps(data, ensure_ascii=False))
        return 0
    if argv[:1] == ["vsix"] and len(argv) == 3:
        vsix(argv[1], argv[2])
        return 0
    sys.stderr.write(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
