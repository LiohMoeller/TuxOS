import unittest

from installer.storage import inventory_entry


class StorageInventory(unittest.TestCase):
    def setUp(self):
        self.disk = {
            "name": "nvme0n1", "path": "/dev/nvme0n1", "type": "disk",
            "vendor": "Samsung", "model": "SSD 980", "tran": "nvme",
            "size": 512 * 1024 ** 3, "mountpoints": [None],
            "children": [{
                "name": "nvme0n1p1", "path": "/dev/nvme0n1p1",
                "type": "part", "partlabel": "EFI", "fstype": "vfat",
                "size": 1024 ** 3, "mountpoints": [None],
            }],
        }

    def test_nvme_metadata_and_partition(self):
        result = inventory_entry(self.disk, "stable-id")
        self.assertEqual(result["id"], "stable-id")
        self.assertEqual(result["vendor"], "Samsung")
        self.assertEqual(result["model"], "SSD 980")
        self.assertEqual(result["transport"], "NVMe")
        self.assertIn("512 GiB", result["label"])
        self.assertEqual(len(result["partitions"]), 1)
        self.assertIn("EFI", result["partitions"][0])
        self.assertEqual(result["mount_status"], "Not mounted")
        self.assertTrue(result["available"])

    def test_sata_virtual_mmc_and_sas_disk_types(self):
        cases = [
            (dict(self.disk, path="/dev/sda", tran="sata"), "SATA"),
            (dict(self.disk, path="/dev/vda", tran="virtio"), "VirtIO"),
            (dict(self.disk, path="/dev/mmcblk0", tran="mmc"), "eMMC"),
            (dict(self.disk, path="/dev/sdb", tran="sas"), "SAS"),
        ]
        for disk, expected in cases:
            with self.subTest(path=disk["path"]):
                self.assertEqual(inventory_entry(disk, disk["path"])["transport"], expected)

    def test_usb_storage_is_labeled_explicitly(self):
        disk = dict(self.disk, path="/dev/sda", tran="usb", name="sda")
        result = inventory_entry(disk, "usb-id")
        self.assertEqual(result["transport"], "USB")
        self.assertIn("USB", result["label"])

    def test_mount_status_includes_partition_mounts(self):
        disk = dict(self.disk)
        disk["children"] = [dict(self.disk["children"][0], mountpoints=["/boot/efi"])]
        result = inventory_entry(disk, "id")
        self.assertEqual(result["mount_status"], "In use")
        self.assertFalse(result["available"])
        self.assertIn("mounted", result["partitions"][0])

    def test_unknown_metadata_is_safe(self):
        result = inventory_entry({"path": "/dev/sdb", "size": 0}, "id")
        self.assertEqual(result["vendor"], "Unknown manufacturer")
        self.assertEqual(result["model"], "Unknown model")
        self.assertEqual(result["size_label"], "Unknown size")
        self.assertIn("Block device", result["transport"])


if __name__ == "__main__":
    unittest.main()
