# Group Safe Dataset Splitter

Creates deterministic train, validation and test partitions while keeping related samples together, such as images from the same inspection run. It audits exact content hashes before the split.

Use Python 3.10 or newer.

```bash
python splitter.py examples/samples.csv --seed 37
python -m unittest -v
```

The input columns are `sample_id,group,label,sha256`. Group IDs must reflect how the data was collected, and SHA-256 values should come from the actual files. The fixture uses synthetic stand-ins. Exact duplicates in different groups are rejected. The assignment heuristically balances sample counts and label proportions toward 60/20/20. Group constraints take precedence. Missing labels are reported for each split.

[Example report](examples/report.json). The tool checks supplied group IDs and exact digests. Perceptually similar images need separate near-duplicate analysis.

**Türkçe:** Aynı kaynaktan gelen örnekleri aynı bölüme koyar, bölümler arası veri sızıntısı riskini azaltır ve eksik sınıfları raporlar. Yapay zekâ destekli portfolyo çalışmasıdır.
