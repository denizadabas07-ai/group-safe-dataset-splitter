from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from splitter import load_rows, partition


class SplitTests(unittest.TestCase):
    def test_all_samples_and_groups_have_one_partition(self):
        rows = load_rows("examples/samples.csv")
        splits = partition(rows, 37)["partitions"]
        sample_ids = [key for row in splits.values() for key in row["sample_ids"]]
        group_ids = [key for row in splits.values() for key in row["groups"]]
        self.assertEqual(len(sample_ids), len(set(sample_ids)))
        self.assertEqual(set(sample_ids), {row["sample_id"] for row in rows})
        self.assertEqual(len(group_ids), len(set(group_ids)))
        self.assertTrue(all(row["count"] > 0 for row in splits.values()))

    def test_order_independent(self):
        rows = load_rows("examples/samples.csv")
        self.assertEqual(partition(rows, 21), partition(list(reversed(rows)), 21))

    def test_cross_group_copy_rejected(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "samples.csv"
            digest = "a" * 64
            path.write_text(f"sample_id,group,label,sha256\nA,g1,ok,{digest}\nB,g2,ok,{digest}\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "different groups"):
                load_rows(path)
