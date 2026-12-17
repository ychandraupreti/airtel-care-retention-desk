"""Check the chart contract against the upstream CSVs."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import pandas as pd
import pytest
from charts import chart_city_bar, chart_resolution_hist, chart_corr_heatmap


@pytest.fixture
def tickets():
    return pd.read_csv('data/clean/tickets.csv')


def test_city_bar_title_has_a_digit(tickets):
    fig = chart_city_bar(tickets)
    try:
        assert isinstance(fig, Figure)
        assert any(ch.isdigit() for ch in fig.axes[0].get_title())
    finally:
        plt.close(fig)


def test_city_bar_y_axis_starts_at_zero(tickets):
    fig = chart_city_bar(tickets)
    try:
        assert fig.axes[0].get_ylim()[0] == 0
    finally:
        plt.close(fig)


def test_city_bar_no_legend(tickets):
    fig = chart_city_bar(tickets)
    try:
        assert fig.axes[0].get_legend() is None
        assert len(fig.axes[0].patches) == 4
    finally:
        plt.close(fig)


def test_hist_title_has_a_digit(tickets):
    fig = chart_resolution_hist(tickets)
    try:
        assert isinstance(fig, Figure)
        assert any(ch.isdigit() for ch in fig.axes[0].get_title())
    finally:
        plt.close(fig)


def test_hist_has_more_than_five_bars(tickets):
    fig = chart_resolution_hist(tickets)
    try:
        assert len(fig.axes[0].patches) > 5
    finally:
        plt.close(fig)


def test_heatmap_title_has_a_digit():
    fig = chart_corr_heatmap(pd.read_csv('outputs/subscriber_features.csv'))
    try:
        assert isinstance(fig, Figure)
        assert any(ch.isdigit() for ch in fig.axes[0].get_title())
    finally:
        plt.close(fig)
