# This modifies only the isolated build of the existing native KCM QA probe.
# Use a known solid green test avatar through the real owner KCM (no auth
# shortcut or root image creation), so visual verification is unambiguous.
from pathlib import Path

path = Path("fixture/users-kcm/tests/lifecycle.cpp")
text = path.read_text().replace("#include <QUrl>", "#include <QUrl>\n#include <QImage>\n#include <QColor>\n#include <QTemporaryFile>")
needle = '''    require(QMetaObject::invokeMethod(module, "avatar", Q_ARG(QString, QStringLiteral("astronaut")),
        Q_ARG(QUrl, avatars.first().toUrl()), Q_ARG(QString, adminPassword)), "INVOKE_AVATAR");'''
replacement = '''    QTemporaryFile visualAvatar;
    require(visualAvatar.open(), "VISUAL_AVATAR");
    QImage visual(256, 256, QImage::Format_RGB32);
    visual.fill(QColor(36, 230, 91));
    require(visual.save(&visualAvatar, "PNG") && visualAvatar.flush(), "VISUAL_AVATAR_IMAGE");
    require(QMetaObject::invokeMethod(module, "avatar", Q_ARG(QString, QStringLiteral("astronaut")),
        Q_ARG(QUrl, QUrl::fromLocalFile(visualAvatar.fileName())), Q_ARG(QString, adminPassword)), "INVOKE_AVATAR");'''
assert text.count(needle) == 1
path.write_text(text.replace(needle, replacement))
