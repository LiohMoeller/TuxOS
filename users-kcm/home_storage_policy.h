// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <QJsonArray>
#include <QJsonObject>
#include <QJsonValue>
#include <QRegularExpression>

namespace TuxOS {
// Homed records its automatically redistributed size in a perMachine
// entry with diskSize and matchMachineId. These may change on login/logout;
// neither alters the storage policy. All other overrides remain unknown.
inline bool safeDiskSizeOverrides(const QJsonValue &perMachine)
{
    if (perMachine.isUndefined() || perMachine.isNull()) return true;
    if (!perMachine.isArray()) return false;
    const auto validId=[](const QJsonValue &value) {
        return value.isString() &&
            QRegularExpression(QStringLiteral("^[0-9a-f]{32}$")).match(value.toString()).hasMatch() &&
            value.toString()!=QStringLiteral("00000000000000000000000000000000");
    };
    for (const auto &entry : perMachine.toArray()) {
        if (!entry.isObject()) return false;
        const auto object=entry.toObject();
        // Exactly the two observed, documented fields, never any storage,
        // discard, resize-mode, path or rebalance-weight override.
        if (object.size()!=2 || !object.contains(QStringLiteral("matchMachineId")) ||
            !object.contains(QStringLiteral("diskSize")) ||
            object.value(QStringLiteral("diskSize")).toInteger(-1)<=0) return false;
        const auto match=object.value(QStringLiteral("matchMachineId"));
        if (match.isArray()) {
            const auto ids=match.toArray();
            if (ids.isEmpty()) return false;
            for (const auto &id : ids) if (!validId(id)) return false;
        } else if (!validId(match)) return false;
    }
    return true;
}
}
