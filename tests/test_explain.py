"""ⓘ açıklamaları: ekrandaki sayıların aynısını kullanır, dışarıdan gelen metni kaçışlar."""

import numpy as np

from finans_paneli import probabilistic as pr
from finans_paneli.ui import explain as ex
from finans_paneli.ui.components import info_html


def _fc():
    q = np.tile(np.linspace(-0.07, 0.09, len(pr.TAUS)), (5, 1))
    return pr.Forecast(horizon=5, last_date=None, last_price=100.0, quantiles=q, generated_at="",
                       state=1.3, annual_vol=0.4, open_stamped=False)


def test_interval_example_uses_displayed_numbers():
    fc = _fc()
    p = fc.prices()
    a, b = pr.BANDS[90]
    html = ex.interval("Örnek AŞ", fc, 2, "TRY")
    assert f"{p[a]:.2f}".replace(".", ",") in html and f"{p[b]:.2f}".replace(".", ",") in html
    assert "100 benzer durumdan yaklaşık 90 tanesinde" in html


def test_info_is_escaped_and_state_reads_direction():
    assert "<script>" not in info_html("<script>x</script>", "a")
    assert "çalkantılı" in ex.state(1.3) and "sakin" in ex.state(0.7) and ex.state(float("nan")) == ""


def test_coverage_judgement():
    assert "iyi ayarlı" in ex.coverage(90.4, 978, 884)
    assert "Hedeften uzak" in ex.coverage(96.0, 978, 939)
