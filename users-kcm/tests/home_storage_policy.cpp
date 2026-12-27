// SPDX-License-Identifier: GPL-2.0-or-later
#include "../home_storage_policy.h"
#include <QJsonDocument>
#include <cstdio>

int main()
{
    using TuxOS::safeDiskSizeOverrides;
    struct Case { const char *json; bool expected; };
    const Case cases[]={
        {R"({})",true},
        {R"({"perMachine":null})",true},
        {R"({"perMachine":[]})",true},
        {R"({"perMachine":[{"diskSize":39883636736,"matchMachineId":"0123456789abcdef0123456789abcdef"}]})",true},
        {R"({"perMachine":[{"diskSize":2147483648,"matchMachineId":["0123456789abcdef0123456789abcdef","abcdef0123456789abcdef0123456789"]}]})",true},
        {R"({"perMachine":[{"diskSize":2147483648,"matchMachineId":"0123456789abcdef0123456789abcdef","luksDiscard":true}]})",false},
        {R"({"perMachine":[{"diskSize":2147483648,"matchMachineId":"0123456789abcdef0123456789abcdef","rebalanceWeight":0}]})",false},
        {R"({"perMachine":[{"diskSize":2147483648,"matchMachineId":"0123456789abcdef0123456789abcdef","autoResizeMode":"off"}]})",false},
        {R"({"perMachine":[{"diskSize":2147483648,"matchMachineId":"0123456789abcdef0123456789abcdef","fileSystemType":"ext4"}]})",false},
        {R"({"perMachine":[{"diskSize":2147483648,"matchMachineId":"0123456789abcdef0123456789abcdef","imagePath":"/other"}]})",false},
        {R"({"perMachine":[{"diskSizeRelative":90,"matchMachineId":"0123456789abcdef0123456789abcdef"}]})",false},
        {R"({"perMachine":[{"diskSize":2147483648,"matchHostname":"anything"}]})",false},
        {R"({"perMachine":[{"diskSize":-1,"matchMachineId":"0123456789abcdef0123456789abcdef"}]})",false},
        {R"({"perMachine":[{"diskSize":1.5,"matchMachineId":"0123456789abcdef0123456789abcdef"}]})",false},
        {R"({"perMachine":[{"diskSize":2147483648,"matchMachineId":"00000000000000000000000000000000"}]})",false},
        {R"({"perMachine":[{"diskSize":2147483648,"matchMachineId":[]}]})",false},
        {R"({"perMachine":[{"diskSize":2147483648,"matchMachineId":"not-a-machine-id"}]})",false},
        {R"({"perMachine":[{"diskSize":2147483648}]})",false},
        {R"({"perMachine":{}})",false},
    };
    for (const auto &test : cases) {
        const auto parsed=QJsonDocument::fromJson(test.json);
        if (!parsed.isObject() || safeDiskSizeOverrides(parsed.object().value(QStringLiteral("perMachine")))!=test.expected) {
            std::fputs("Unexpected homed perMachine classification\n",stderr);
            return 1;
        }
    }
    return 0;
}
