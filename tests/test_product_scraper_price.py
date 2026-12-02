"""Tests for Kindle price parsing in ProductScraper."""

from unittest.mock import patch

import pytest
from bs4 import BeautifulSoup


@pytest.fixture
def scraper():
    with patch('kdp_scout.collectors.product_scraper.rate_registry'):
        from kdp_scout.collectors.product_scraper import ProductScraper
        return ProductScraper()


def _soup(html):
    return BeautifulSoup(html, 'html.parser')


# Trimmed from a live 2026 Amazon page for a Kindle Unlimited title.
KU_SWATCH = '''
<div id="tmmSwatches">
  <div class="swatchElement selected" id="tmm-grid-swatch-KINDLE">
    <span class="slot-title"><span aria-label="Kindle Format:">Kindle</span></span>
    <span class="slot-price"><span class="a-color-price">$0.00</span></span>
    <span class="slot-extraMessage"><span class="kindleExtraMessage">
      <span class="a-size-mini">or <span class="a-color-price">$4.99</span> to buy</span>
    </span></span>
  </div>
  <div class="swatchElement" id="tmm-grid-swatch-AUDIO_DOWNLOAD">
    Audiobook <span class="a-color-price">$0.99</span> with membership
  </div>
  <div class="swatchElement" id="tmm-grid-swatch-PAPERBACK">
    Paperback <span class="slot-price"><span class="a-color-price">$9.99</span></span>
  </div>
</div>
'''

KU_BUYBOX = '''
<div id="buybox">
  <div id="kuUpsell_desktop_feature_div">Read and Listen for Free</div>
  <div id="KindleALCLegacy_feature_div">
    <span class="a-price apex-pricetopay-value"><span class="a-offscreen"></span>
      <span class="a-price-symbol">$</span><span class="a-price-whole">4<span
      class="a-price-decimal">.</span></span><span class="a-price-fraction">99</span></span>
    <span class="apex-basisprice-value"><span class="a-offscreen">$9.99</span></span>
  </div>
  <div id="audibleNarrationTandem">Add an audiobook for <span class="a-color-price">$1.99</span></div>
</div>
'''


def test_buybox_price_to_pay(scraper):
    assert scraper._parse_kindle_price(_soup(KU_BUYBOX + KU_SWATCH)) == 4.99


def test_ku_swatch_skips_zero_and_uses_buy_price(scraper):
    assert scraper._parse_kindle_price(_soup(KU_SWATCH)) == 4.99


def test_non_ku_swatch_slot_price(scraper):
    html = '''
    <div class="swatchElement" id="tmm-grid-swatch-KINDLE">
      Kindle <span class="slot-price"><span class="a-color-price">$2.99</span></span>
    </div>'''
    assert scraper._parse_kindle_price(_soup(html)) == 2.99


def test_legacy_kindle_price_id(scraper):
    html = '<span id="kindle-price">$5.99</span>'
    assert scraper._parse_kindle_price(_soup(html)) == 5.99


def test_legacy_swatch_without_ids(scraper):
    html = '<div class="swatchElement">Kindle $0.00 or $3.99 to buy</div>'
    assert scraper._parse_kindle_price(_soup(html)) == 3.99


def test_only_zero_price_returns_none(scraper):
    html = '''
    <div class="swatchElement" id="tmm-grid-swatch-KINDLE">
      Kindle <span class="slot-price"><span class="a-color-price">$0.00</span></span>
    </div>'''
    assert scraper._parse_kindle_price(_soup(html)) is None


def test_ignores_non_kindle_prices(scraper):
    # Print list price, audiobook add-on and paperback price must not leak in.
    html = '''
    <span class="apex-basisprice-value"><span class="a-offscreen">$9.99</span></span>
    <div id="audibleNarrationTandem"><span class="a-color-price">$1.99</span></div>
    <div class="swatchElement" id="tmm-grid-swatch-PAPERBACK">Paperback $9.99</div>
    <span id="price">$12.99</span>'''
    assert scraper._parse_kindle_price(_soup(html)) is None
