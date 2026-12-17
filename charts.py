"""C5: return in-memory figures; do not display or save image files."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

METROS = ['Bengaluru', 'Delhi', 'Hyderabad', 'Mumbai']


def chart_city_bar(tickets):
    means = tickets.dropna(subset=['resolution_hours']).groupby('city')['resolution_hours'].mean().reindex(METROS)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(means.index, means.values)
    ax.set_ylim(bottom=0)
    ax.set_ylabel('Mean resolution (hours)')
    ax.set_title(f'{means.idxmax()} has the highest metro mean: {means.max():.2f} hours')
    fig.tight_layout()
    return fig


def chart_resolution_hist(tickets):
    hours = tickets['resolution_hours'].dropna()
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.hist(hours, bins=30)
    ax.set_xlabel('Resolution time (hours)')
    ax.set_ylabel('Closed tickets')
    ax.set_title(f'Resolution times are right-skewed; median {hours.median():.1f} hours')
    fig.tight_layout()
    return fig


def chart_corr_heatmap(features):
    # Full numeric feature matrix, including leakage candidates for exploratory audit only.
    corr = features.select_dtypes(include='number').corr()
    # Find strongest absolute correlation with churn, excluding the diagonal.
    target = corr['churned'].drop('churned').dropna()
    name = target.abs().idxmax()
    fig, ax = plt.subplots(figsize=(12, 9))
    sns.heatmap(corr, vmin=-1, vmax=1, center=0, cmap='coolwarm', annot=True, fmt='.2f', ax=ax)
    ax.set_title(f'Strongest churn correlation: {name} (r={target[name]:.2f})')
    fig.tight_layout()
    return fig
