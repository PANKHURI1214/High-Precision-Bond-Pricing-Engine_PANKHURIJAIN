from bond_engine.cli import main


def test_cli_price_and_curve(root, capsys):
    bonds, hol, curve = (str(root / "data" / n) for n in
                         ("bonds_sample.csv", "holidays.csv", "curve_sample.csv"))
    assert main(["price", bonds, "--settle", "2025-03-03", "--holidays", hol]) == 0
    out = capsys.readouterr().out
    assert "UST10Y" in out and "STUB7Y" in out
    assert main(["curve", bonds, curve, "--settle", "2025-03-03", "--holidays", hol]) == 0
    assert "ZERO3Y" in capsys.readouterr().out
