# =============================================================================
# V4.7.2 WEEKLY ALL SENDS + DAILY MULTI IMAGE / CAROUSEL
# - 주간 카드·그래프: 선택 주차 실제 7일 내 모든 발송건 반영
# - 일일 이미지: 01/02 고정 해제, 발송 순서대로 01/02/03... 무제한 연결
# - 한 소재 다중 이미지: 이전/다음 버튼 순환
# =============================================================================
# =============================================================================
# V4.7 DAILY MATERIAL RESPONSE ANALYSIS
# - 일일실적 오전/오후 소재에 소재연령로우 · 소재지역로우 자동 연결
# - 전체 반응 요약 / 성·연령 CTR(Uniq) / 지역 지도 / TOP5·LOW5
# - 기존 타겟분석 메뉴 유지
# =============================================================================
# =============================================================================
# V4.6.1 WEEKLY KPI SHARE CARDS
# - MMS 실적 비중 uses Google/Excel 전체실적 tab (일자 / 주문금액)
# - Weekly card delta colors: 상승 빨강 / 하락 파랑 / 동일 검정
# - MMS share card simplified to title / share / previous-week delta only
# =============================================================================
# =============================================================================
# V4.6 FINAL WEEKLY REPORT FORMAT
# - Weekly KPI summary 3 lines fixed
# - One interpretive summary line (metric change + cause only)
# - Product insights max 3 / operation insights max 3 / next-week actions 4
# - Semantic product-name shortening and target-only expansion recommendation
# =============================================================================
# =============================================================================
# V4.4.72 LOW-PERFORMANCE AMOUNT HISTORY
# - Weekly low-performance replacement lines now include every historical order amount
# - Existing repeated-underperformance criteria and all other logic preserved.
# =============================================================================
# =============================================================================
# V4.4.65 CLEAN / REFACTOR
# - V4.4.64 behavior preserved.
# - Removed unused legacy helper layers only.
# - Active daily/weekly output paths unchanged.
# =============================================================================

# 상품 식별 원칙:
# - 동일 코드 또는 동일 모델/본품/용량·수량 fingerprint -> 동일 product master로 과거 이력 연결 가능
# - 단, 증정품/추가구성 차이는 _product_variant_key로 별도 보존
# - 성과 집계/재편성 추천에서 variant가 실질적으로 다른 판매구성이면 별도 행 유지

# VERIFIED BASE: app_v4_2_8_gender_target_filter.py + promotion columns
# VERIFIED BUILD: V4.2.8-20260719-GENDER-TARGET-FILTER\n# PATCH BUILD: V4.5.4-V6-DAILY-HISTORY-TARGET-PRICE-FIX
# - Weekly insight sentences joined with → and terminal periods removed
# - New/core product names include actual order amounts
# - Sourcing conditions use slash-separated display

import io
import math
import numbers
import os
import hashlib
import html as _html
from pathlib import Path
import re
from datetime import datetime
from typing import Iterable

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
import urllib3
import streamlit as st
import streamlit.components.v1 as components


st.set_page_config(
    page_title="MMS AI Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
:root {
    --bg: #f5f7fb;
    --surface: #ffffff;
    --surface-soft: #f8fafc;
    --border: #e4e8ef;
    --text: #1f2937;
    --muted: #6b7280;
    --primary: #2f6fec;
    --primary-soft: #eef4ff;
    --success: #2e8b57;
    --warning: #d69e00;
    --danger: #d64545;
    --shadow: 0 6px 20px rgba(25, 42, 70, 0.06);
}

html, body, [class*="css"] {
    font-family: "Pretendard", "Noto Sans KR", "Apple SD Gothic Neo", sans-serif;
    color: var(--text);
}

.stApp {
    background: var(--bg);
}

.block-container {
    max-width: 100%;
    padding: 2.4rem 1.4rem 3rem;
}

[data-testid="stSidebar"] {
    background: #ffffff;
    border-right: 1px solid var(--border);
}

[data-testid="stSidebar"] .block-container {
    padding-top: 1.5rem;
}

.sidebar-navigation-title {
    color: #111827;
    font-size: 15px;
    font-weight: 850;
    letter-spacing: -0.2px;
    margin: 18px 0 9px;
}

.sidebar-menu-group-title {
    color: var(--muted);
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0.3px;
    margin: 10px 0 6px;
}

.sidebar-menu-divider {
    height: 1px;
    background: var(--border);
    margin: 12px 0 10px;
}

.app-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 20px;
    background: linear-gradient(135deg, #ffffff 0%, #f7faff 100%);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 22px 24px;
    box-shadow: var(--shadow);
    margin-bottom: 16px;
}

.app-title {
    font-size: 30px;
    font-weight: 800;
    letter-spacing: -0.7px;
    margin: 0;
    line-height: 1.35;
}

.app-subtitle {
    color: var(--muted);
    font-size: 14px;
    margin-top: 6px;
}

.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    background: var(--primary-soft);
    color: #2859bb;
    border: 1px solid #d8e5ff;
    border-radius: 999px;
    padding: 9px 14px;
    font-size: 13px;
    white-space: nowrap;
}

.section-title {
    font-size: 21px;
    font-weight: 800;
    letter-spacing: -0.4px;
    margin: 24px 0 12px;
    padding-left: 12px;
    border-left: 4px solid var(--primary);
}

.home-section-spacer {
    height: 24px;
}

.subsection-title {
    font-size: 17px;
    font-weight: 750;
    margin: 18px 0 10px;
}

.card-shell {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 18px;
    box-shadow: var(--shadow);
    margin-bottom: 14px;
}

.metric-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 16px 17px;
    min-height: 98px;
    box-shadow: 0 3px 12px rgba(25, 42, 70, 0.04);
    transition: transform .15s ease, box-shadow .15s ease;
}

.metric-card:hover {
    transform: translateY(-1px);
    box-shadow: 0 7px 18px rgba(25, 42, 70, 0.08);
}

.metric-label {
    font-size: 12px;
    color: var(--muted);
    font-weight: 650;
    margin-bottom: 8px;
}

.metric-value {
    font-size: 23px;
    font-weight: 800;
    letter-spacing: -0.5px;
    line-height: 1.2;
}

.metric-delta {
    font-size: 12px;
    margin-top: 8px;
    color: var(--muted);
}

/* 주간실적 카드 전주대비 색상: 상승=빨강 / 하락=파랑 / 동일=검정 */
.weekly-delta-up { color: #d64545 !important; }
.weekly-delta-down { color: #2f6fec !important; }
.weekly-delta-flat { color: #111827 !important; }

/* 주간실적 1·2번째 줄: 현재값과 전주 대비를 가로 배치해 카드 높이 축소 */
.weekly-kpi-card {
    min-height: 78px;
    padding: 12px 14px;
}

.weekly-kpi-card .metric-label {
    margin-bottom: 6px;
}

.weekly-kpi-value-row {
    display: flex;
    align-items: baseline;
    justify-content: flex-start;
    gap: 7px;
    min-width: 0;
}

.weekly-kpi-value-row .metric-value {
    flex: 0 1 auto;
    min-width: 0;
    font-size: clamp(18px, 1.45vw, 23px);
    white-space: nowrap;
}

.weekly-kpi-value-row .metric-delta {
    flex: 0 0 auto;
    margin-top: 0;
    font-size: 11px;
    line-height: 1.2;
    text-align: left;
    white-space: nowrap;
}

/* 주간 핵심실적 CTR·CVR: 전체 / MMS / RCS를 한 카드에서 가로 비교 */
.weekly-channel-kpi-card {
    min-height: 116px;
}
.weekly-channel-kpi-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    align-items: start;
}
.weekly-channel-kpi-cell {
    min-width: 0;
    padding: 0 5px;
    text-align: center;
}
.weekly-channel-kpi-cell:first-child { padding-left: 0; }
.weekly-channel-kpi-cell:last-child { padding-right: 0; }
.weekly-channel-kpi-cell + .weekly-channel-kpi-cell {
    border-left: 1px solid var(--border);
}
.weekly-channel-kpi-name {
    color: var(--muted);
    font-size: 11px;
    font-weight: 700;
    margin-bottom: 4px;
}
.weekly-channel-kpi-value {
    font-size: clamp(15px, 1.25vw, 21px);
    font-weight: 800;
    line-height: 1.25;
    white-space: nowrap;
}
.weekly-channel-kpi-delta {
    font-size: 11px;
    font-weight: 650;
    margin-top: 4px;
    white-space: nowrap;
}

/* 주간 핵심실적 카드: 전체 9개 카드를 같은 높이로, 내부 내용은 중앙 정렬 */
.weekly-core-kpi-card {
    height: 105px;
    min-height: 105px;
    padding: 10px 12px;
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    justify-content: center;
    overflow: visible !important;
    position: relative;
}
.weekly-core-kpi-card .metric-label {
    margin-bottom: 5px;
}
.weekly-core-kpi-card.weekly-channel-kpi-card {
    height: 105px;
    min-height: 105px;
    z-index: 1;
}
.weekly-core-kpi-card.weekly-channel-kpi-card:hover,
.weekly-core-kpi-card.weekly-channel-kpi-card:focus-within {
    z-index: 10010;
}
.weekly-core-kpi-card .weekly-channel-kpi-name { margin-bottom: 2px; }
.weekly-core-kpi-card .weekly-channel-kpi-delta { margin-top: 2px; }
.weekly-channel-kpi-grid { overflow: visible !important; }
.weekly-channel-kpi-cell {
    position: relative;
    cursor: help;
    overflow: visible !important;
}
.weekly-channel-kpi-cell:hover { z-index: 10011; }
.weekly-channel-kpi-tooltip {
    display: none;
    position: absolute;
    left: 0;
    top: calc(100% - 2px);
    bottom: auto;
    z-index: 10020;
    width: min(570px, calc(100vw - 44px));
    min-width: 0;
    max-height: 315px;
    overflow-y: auto;
    overflow-x: hidden;
    padding: 10px;
    border-radius: 9px;
    background: rgba(17, 24, 39, .98);
    color: #fff;
    text-align: left;
    box-shadow: 0 9px 26px rgba(15, 23, 42, .25);
    pointer-events: auto;
    box-sizing: border-box;
}
.weekly-channel-kpi-cell:hover .weekly-channel-kpi-tooltip,
.weekly-channel-kpi-cell:focus-within .weekly-channel-kpi-tooltip {
    display: block;
}
.weekly-channel-kpi-cell:nth-child(3) .weekly-channel-kpi-tooltip {
    left: auto;
    right: 0;
}
.weekly-channel-kpi-tooltip-title {
    font-size: 12px;
    font-weight: 800;
    margin-bottom: 8px;
    white-space: nowrap;
}
.weekly-channel-kpi-tooltip-table {
    display: grid;
    grid-template-columns: minmax(115px, 1.25fr) minmax(100px, 1.15fr) minmax(70px, .85fr) minmax(75px, .9fr) minmax(70px, .8fr);
    font-size: 11px;
    line-height: 1.4;
    border: 1px solid rgba(255,255,255,.16);
    border-radius: 6px;
    overflow: hidden;
}
.weekly-channel-kpi-tooltip-cell {
    padding: 6px 5px;
    border-right: 1px solid rgba(255,255,255,.12);
    border-bottom: 1px solid rgba(255,255,255,.12);
    overflow-wrap: anywhere;
    word-break: keep-all;
    min-width: 0;
}
.weekly-channel-kpi-tooltip-cell:nth-child(5n) {
    border-right: none;
}
.weekly-channel-kpi-tooltip-cell:nth-last-child(-n + 5) {
    border-bottom: none;
}
.weekly-channel-kpi-tooltip-head {
    background: rgba(255,255,255,.1);
    font-weight: 800;
    white-space: nowrap;
}
.weekly-channel-kpi-tooltip-empty {
    font-size: 12px;
    color: #e5e7eb;
}

/* 주간실적 3번째 줄: 성별·연령 타겟별 CTR / SPM */
.weekly-target-card {
    min-height: 92px;
    margin-top: 14px;
    padding: 12px 14px;
}

.weekly-target-card .metric-label {
    color: var(--muted);
    font-size: 12px;
    font-weight: 650;
    margin-bottom: 8px;
}

.weekly-target-metrics {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    align-items: center;
}

.weekly-target-metric {
    min-width: 0;
    position: relative;
    cursor: help;
}

.weekly-target-card {
    overflow: visible !important;
    position: relative;
}

.weekly-target-card:hover {
    z-index: 1000;
}

.weekly-target-metrics {
    overflow: visible !important;
}

.weekly-target-tooltip {
    display: none;
    position: absolute;
    bottom: calc(100% + 10px);
    left: 0;
    z-index: 99999;
    width: max-content;
    min-width: 320px;
    max-width: min(520px, calc(100vw - 48px));
    max-height: 360px;
    overflow-x: hidden;
    overflow-y: auto;
    padding: 10px 12px;
    border-radius: 9px;
    background: rgba(17, 24, 39, 0.97);
    color: #ffffff;
    font-size: 12px;
    font-weight: 500;
    line-height: 1.5;
    text-align: left;
    white-space: normal;
    overflow-wrap: anywhere;
    word-break: keep-all;
    box-sizing: border-box;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.24);
    pointer-events: none;
}

.weekly-target-tooltip::after {
    content: "";
    position: absolute;
    top: 100%;
    left: 22px;
    border: 6px solid transparent;
    border-top-color: rgba(17, 24, 39, 0.97);
}

.weekly-target-metric:last-child .weekly-target-tooltip {
    left: auto;
    right: 0;
}

.weekly-target-metric:last-child .weekly-target-tooltip::after {
    left: auto;
    right: 22px;
}

/* 오른쪽 절반의 타겟 카드는 툴팁을 우측 기준으로 열어 화면 밖 이탈을 방지 */
.weekly-target-card-pos-right .weekly-target-tooltip {
    left: auto;
    right: 0;
}

.weekly-target-card-pos-right .weekly-target-tooltip::after {
    left: auto;
    right: 22px;
}

.weekly-target-metric:hover .weekly-target-tooltip {
    display: block;
}

.weekly-target-tooltip-title {
    font-weight: 800;
    margin-bottom: 7px;
}

.weekly-target-tooltip-line {
    white-space: normal;
    overflow-wrap: anywhere;
    word-break: keep-all;
}

.weekly-target-tooltip-table {
    display: grid;
    grid-template-columns: minmax(120px, 2.2fr) minmax(82px, 1fr) minmax(58px, .7fr) minmax(52px, .6fr);
    width: 100%;
    gap: 0;
    border: 1px solid rgba(255, 255, 255, 0.18);
    border-radius: 7px;
    overflow: hidden;
}

.weekly-target-tooltip-cell {
    min-width: 0;
    padding: 6px 7px;
    border-right: 1px solid rgba(255, 255, 255, 0.12);
    border-bottom: 1px solid rgba(255, 255, 255, 0.12);
    white-space: normal;
    overflow-wrap: anywhere;
    word-break: keep-all;
    box-sizing: border-box;
}

.weekly-target-tooltip-cell:nth-child(4n) {
    border-right: 0;
}

.weekly-target-tooltip-cell:nth-last-child(-n + 4) {
    border-bottom: 0;
}

.weekly-target-tooltip-head {
    font-weight: 800;
    background: rgba(255, 255, 255, 0.10);
    white-space: nowrap;
}

.weekly-target-tooltip-cell:nth-child(4n),
.weekly-target-tooltip-head:nth-child(4n) {
    text-align: right;
}

.weekly-target-metric + .weekly-target-metric {
    border-left: 1px solid var(--border);
    padding-left: 12px;
}

.weekly-target-metric-name {
    color: var(--muted);
    font-size: 12px;
    font-weight: 650;
    margin-bottom: 4px;
}

.weekly-target-metric-value {
    color: #111827;
    font-size: clamp(18px, 1.45vw, 23px);
    font-weight: 800;
    letter-spacing: -0.5px;
    line-height: 1.2;
}

.weekly-target-metric-value-row {
    display: flex;
    align-items: baseline;
    justify-content: flex-start;
    gap: 7px;
    min-width: 0;
}

.weekly-target-metric-delta {
    flex: 0 0 auto;
    font-size: 11px;
    line-height: 1.2;
    text-align: left;
    white-space: nowrap;
}

/* 주간실적 KPI 하단 구성비 카드 */
.weekly-breakdown-card {
    min-height: 230px;
    margin-top: 14px;
    padding: 18px 20px;
}

.weekly-mms-share-card {
    display: flex;
    flex-direction: column;
}

.weekly-mms-share-layout {
    display: grid;
    grid-template-columns: 180px minmax(0, 1fr);
    gap: 24px;
    align-items: center;
    flex: 1;
}

.weekly-mms-donut-wrap {
    display: flex;
    align-items: center;
    justify-content: center;
}

.weekly-mms-donut {
    position: relative;
    width: 160px;
    height: 160px;
}

.weekly-mms-donut svg {
    width: 160px;
    height: 160px;
    transform: rotate(-90deg);
    overflow: visible;
}

.weekly-mms-donut-center {
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
}

.weekly-mms-donut-value {
    font-size: 28px;
    font-weight: 800;
    color: var(--primary);
    letter-spacing: -0.5px;
    line-height: 1.1;
}

.weekly-mms-donut-label {
    margin-top: 6px;
    font-size: 11px;
    font-weight: 700;
    color: #334155;
}

.weekly-mms-info {
    min-width: 0;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 14px;
}

.weekly-mms-amount-label {
    font-size: 11px;
    color: var(--muted);
    font-weight: 700;
    margin-bottom: 3px;
}

.weekly-mms-amount-value {
    font-size: 20px;
    font-weight: 800;
    letter-spacing: -0.3px;
    line-height: 1.2;
}

.weekly-mms-info .metric-delta {
    margin-top: 2px;
}

/* 주간실적 4번째 줄: MMS 비중/상품 편성 카드의 높이를 간결하게 통일 */
.weekly-breakdown-equal {
    height: 216px;
    min-height: 216px;
    box-sizing: border-box;
    padding: 14px 16px;
}
.weekly-breakdown-equal .weekly-mms-share-layout {
    grid-template-columns: 132px minmax(0, 1fr);
    gap: 14px;
}
.weekly-breakdown-equal .weekly-mms-donut,
.weekly-breakdown-equal .weekly-mms-donut svg {
    width: 132px;
    height: 132px;
}
.weekly-breakdown-equal .weekly-mms-info {
    gap: 6px;
}
.weekly-mms-amounts-row {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    column-gap: 10px;
    align-items: start;
}
.weekly-mms-amounts-row > div {
    min-width: 0;
}
.weekly-breakdown-equal .weekly-mms-amount-value {
    font-size: clamp(13px, 1.25vw, 18px);
    overflow-wrap: anywhere;
}
.weekly-breakdown-equal .weekly-mms-weekday-wrap {
    margin-top: 6px;
    padding-top: 6px;
}
.weekly-breakdown-equal .weekly-mms-weekday-grid {
    gap: 5px;
}
.weekly-breakdown-equal .weekly-mms-weekday-item {
    padding: 5px 3px;
}
.weekly-breakdown-equal .weekly-mms-weekday-value {
    font-size: 13px;
}
@media (max-width: 1050px) {
    .weekly-breakdown-equal {
        height: auto;
        min-height: 216px;
    }
    .weekly-breakdown-equal .weekly-mms-share-layout {
        grid-template-columns: 112px minmax(0, 1fr);
        gap: 10px;
    }
    .weekly-breakdown-equal .weekly-mms-donut,
    .weekly-breakdown-equal .weekly-mms-donut svg {
        width: 112px;
        height: 112px;
    }
}
@media (max-width: 640px) {
    .weekly-breakdown-equal .weekly-mms-share-layout {
        grid-template-columns: 1fr;
    }
    .weekly-breakdown-equal .weekly-mms-donut-wrap {
        justify-content: center;
    }
}

/* 주간 MMS 실적 비중 카드: 월~금 요일별 MMS 비중 */
.weekly-mms-weekday-wrap {
    margin-top: 12px;
    padding-top: 12px;
    border-top: 1px solid var(--border);
}

.weekly-mms-weekday-label {
    color: var(--muted);
    font-size: 11px;
    font-weight: 700;
    margin-bottom: 7px;
}

.weekly-mms-weekday-grid {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 8px;
}

.weekly-mms-weekday-item {
    min-width: 0;
    padding: 7px 8px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--surface-soft);
    text-align: center;
}

.weekly-mms-weekday-name {
    color: var(--muted);
    font-size: 10px;
    font-weight: 700;
    margin-bottom: 2px;
}

.weekly-mms-weekday-value {
    color: #111827;
    font-size: 14px;
    font-weight: 800;
    line-height: 1.2;
    white-space: nowrap;
}

.weekly-breakdown-card .metric-label {
    font-size: 13px;
    margin-bottom: 12px;
}

.weekly-breakdown-main {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 18px;
}

.weekly-breakdown-value {
    font-size: 30px;
    font-weight: 800;
    letter-spacing: -0.6px;
    line-height: 1.1;
}

.weekly-breakdown-sub {
    color: var(--muted);
    font-size: 12px;
    margin-top: 6px;
    line-height: 1.55;
}

.weekly-breakdown-delta {
    color: var(--muted);
    font-size: 12px;
    white-space: nowrap;
    padding-bottom: 2px;
}

.weekly-mix-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    margin-top: 8px;
}

.weekly-mix-item {
    padding: 2px 16px;
    min-width: 0;
}

.weekly-mix-item:first-child {
    padding-left: 0;
}

.weekly-mix-item:last-child {
    padding-right: 0;
}

.weekly-mix-item + .weekly-mix-item {
    border-left: 1px solid var(--border);
}

.weekly-mix-name {
    color: var(--muted);
    font-size: 12px;
    font-weight: 700;
    margin-bottom: 4px;
}

.weekly-mix-value {
    font-size: 22px;
    font-weight: 800;
    letter-spacing: -0.4px;
    line-height: 1.2;
}

.weekly-mix-meta {
    color: var(--muted);
    font-size: 11px;
    margin-top: 6px;
    line-height: 1.45;
}

@media (max-width: 900px) {
    .weekly-breakdown-card {
        min-height: 0;
    }
    .weekly-breakdown-main {
        align-items: flex-start;
        flex-direction: column;
        gap: 6px;
    }
    .weekly-mms-share-layout {
        grid-template-columns: 1fr;
        gap: 14px;
    }
    .weekly-mms-donut-wrap {
        justify-content: flex-start;
    }
    .weekly-mix-grid {
        grid-template-columns: 1fr;
        gap: 10px;
    }
    .weekly-mix-item,
    .weekly-mix-item:first-child,
    .weekly-mix-item:last-child {
        padding: 8px 0;
    }
    .weekly-mix-item + .weekly-mix-item {
        border-left: 0;
        border-top: 1px solid var(--border);
    }
}

.insight-box {
    background: linear-gradient(180deg, #f8fbff 0%, #f3f7fd 100%);
    border: 1px solid #dfe8f5;
    border-radius: 14px;
    padding: 18px 20px;
    line-height: 1.6;
    white-space: pre-wrap;
    box-shadow: 0 3px 12px rgba(25, 42, 70, 0.035);
}

/* 일일실적 소재 반응 분석 */
.daily-response-kpi-card {
    min-height: 104px;
}
.daily-response-kpi-card .metric-value {
    font-size: 25px;
}
.daily-response-rank-title {
    font-size: 14px;
    font-weight: 800;
    margin: 8px 0 7px;
}
.daily-response-rank-title.top { color: #ef4444; }
.daily-response-rank-title.low { color: #2563eb; }
.daily-response-note {
    color: var(--muted);
    font-size: 12px;
    line-height: 1.55;
    margin-top: 6px;
}

/* V4.7.1 일일실적 캠페인 KPI 한 줄 */
.daily-campaign-kpi-grid {
    display: grid;
    grid-template-columns: repeat(8, minmax(118px, 1fr));
    gap: 8px;
    width: 100%;
    overflow-x: auto;
    padding: 2px 0 6px;
    margin: 2px 0 14px;
}
.daily-campaign-kpi-grid .metric-card {
    min-height: 82px;
    padding: 12px 13px;
    box-shadow: 0 2px 8px rgba(25, 42, 70, 0.035);
}
.daily-campaign-kpi-grid .metric-label {
    font-size: 11px;
    margin-bottom: 6px;
    white-space: nowrap;
}
.daily-campaign-kpi-grid .metric-value {
    font-size: 19px;
    white-space: nowrap;
}
@media (max-width: 1200px) {
    .daily-campaign-kpi-grid {
        grid-template-columns: repeat(8, 118px);
    }
}

.asset-card {
    border: 1px solid var(--border);
    border-radius: 14px;
    background: var(--surface);
    padding: 14px;
    box-sizing: border-box;
    box-shadow: 0 3px 12px rgba(25, 42, 70, 0.045);
}

/* 문구 카드가 좌우 전체 높이의 기준이 됨 */
.asset-message-card {
    height: auto;
    min-height: 320px;
    overflow: visible;
    white-space: pre-wrap;
    font-size: 15px;
    line-height: 1.75;
    background: #fbfcfe;
}

/* 이미지 자체 높이가 row를 늘리지 않도록 카드 안에 absolute 배치 */
.asset-image-card {
    position: relative;
    height: 100%;
    min-height: 320px;
    overflow: hidden;
    background: var(--surface);
}

.asset-image-card img {
    position: absolute;
    inset: 14px;
    width: calc(100% - 28px);
    height: calc(100% - 28px);
    min-height: 0;
    max-height: none;
    object-fit: contain;
    object-position: center center;
    border-radius: 10px;
}

.asset-empty {
    height: 398px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: var(--muted);
    text-align: center;
}

[data-testid="stDataFrame"] {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    overflow: hidden;
    box-shadow: 0 3px 12px rgba(25, 42, 70, 0.04);
}

[data-testid="stDataFrame"] [role="columnheader"] {
    background: #f5f8fc !important;
    font-weight: 750 !important;
}

[data-testid="stSelectbox"] > div,
[data-testid="stDateInput"] > div,
[data-testid="stMultiSelect"] > div {
    background: var(--surface);
    border-radius: 10px;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background: #eef2f7;
    padding: 5px;
    border-radius: 12px;
}

.stTabs [data-baseweb="tab"] {
    border-radius: 9px;
    padding: 8px 14px;
    font-weight: 700;
}

.stTabs [aria-selected="true"] {
    background: #ffffff !important;
    color: var(--primary) !important;
    box-shadow: 0 2px 8px rgba(25, 42, 70, 0.08);
}

div[data-testid="stPlotlyChart"] {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 8px;
    box-shadow: 0 3px 12px rgba(25, 42, 70, 0.04);
}

.stButton > button,
.stDownloadButton > button {
    border-radius: 10px;
    font-weight: 750;
    border: 1px solid #d5deed;
}

.stDownloadButton > button {
    background: var(--primary);
    color: #ffffff;
    border-color: var(--primary);
}

hr {
    border: 0;
    border-top: 1px solid var(--border);
}

/* 일일 상품 인사이트: 가독성 확보 */
.compact-insight {
    font-size: 16px !important;
    line-height: 1.72 !important;
    margin: 0;
    padding: 2px 0;
}
.compact-insight .insight-row {
    font-size: 16px !important;
    line-height: 1.72 !important;
    margin: 0 0 9px 0 !important;
    padding: 0;
}
.compact-insight .evidence {
    color: var(--muted);
    font-size: 13px !important;
    line-height: 1.55 !important;
}
[data-testid="stExpander"] details summary {
    padding-top: 0.55rem;
    padding-bottom: 0.55rem;
}
[data-testid="stExpander"] details > div {
    padding-top: 0.25rem;
}


/* V4.4.35 발송소재 실제 이미지 하단을 MMS 문구 [KT] 하단과 동기화 */
[data-testid="stHorizontalBlock"]:has(.asset-message-card) {
    align-items: stretch !important;
}
[data-testid="stHorizontalBlock"]:has(.asset-message-card) > [data-testid="stColumn"] {
    align-self: stretch !important;
    display: flex !important;
    flex-direction: column !important;
}
[data-testid="stHorizontalBlock"]:has(.asset-message-card) > [data-testid="stColumn"] > div,
[data-testid="stHorizontalBlock"]:has(.asset-message-card) > [data-testid="stColumn"] [data-testid="stVerticalBlock"],
[data-testid="stHorizontalBlock"]:has(.asset-message-card) > [data-testid="stColumn"] [data-testid="stVerticalBlockBorderWrapper"] {
    flex: 1 1 auto !important;
    height: 100% !important;
}
[data-testid="stHorizontalBlock"]:has(.asset-message-card) .asset-card {
    width: 100% !important;
    height: 100% !important;
    min-height: 430px !important;
    box-sizing: border-box !important;
}
[data-testid="stHorizontalBlock"]:has(.asset-message-card) .asset-message-card {
    height: 100% !important;
    min-height: 430px !important;
    overflow: visible !important;
}
[data-testid="stHorizontalBlock"]:has(.asset-message-card) .asset-image-card {
    position: relative !important;
    height: 100% !important;
    min-height: 430px !important;
    padding: 0 !important;
    overflow: hidden !important;
}
[data-testid="stHorizontalBlock"]:has(.asset-message-card) .asset-image-card img {
    position: absolute !important;
    inset: 0 !important;
    width: 100% !important;
    height: 100% !important;
    min-width: 0 !important;
    min-height: 0 !important;
    max-width: 100% !important;
    max-height: 100% !important;
    object-fit: contain !important;
    object-position: top center !important;
    transform: none !important;
    margin: 0 !important;
    padding: 0 !important;
    display: block !important;
}

/* 주간실적 MMS 문구: 긴 문구는 고정 높이 안에서 세로 스크롤 */
[data-testid="stHorizontalBlock"]:has(.weekly-message-card) .asset-card {
    height: 390px !important;
    min-height: 390px !important;
    max-height: 390px !important;
}
[data-testid="stHorizontalBlock"]:has(.weekly-message-card) .weekly-message-card {
    overflow-y: auto !important;
    overflow-x: hidden !important;
    overflow-wrap: anywhere !important;
}


/* V4.4.30 발송소재: 원본 이미지 비율은 유지하고 좌우 박스 하단만 정확히 맞춤 */
.daily-asset-pair {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1.35fr);
    gap: 1rem;
    align-items: stretch;
    width: 100%;
}
.daily-asset-pair .asset-card {
    min-height: 0 !important;
    margin: 0;
}
.daily-asset-pair .asset-image-card {
    /* 이미지 자체 높이가 Grid 행 높이를 키우지 않도록 카드 안에 절대배치 */
    position: relative;
    overflow: hidden;
    padding: 0;
    min-height: 0 !important;
    background: var(--surface);
}
.daily-asset-pair .asset-image-card img {
    /* 오른쪽 MMS 문구 카드가 정한 높이 안에서만 원본 전체 노출 */
    position: absolute !important;
    top: 20px !important;
    right: 20px !important;
    bottom: 20px !important;
    left: 20px !important;
    width: calc(100% - 40px) !important;
    height: calc(100% - 40px) !important;
    min-width: 0 !important;
    min-height: 0 !important;
    max-width: calc(100% - 40px) !important;
    max-height: calc(100% - 40px) !important;
    object-fit: contain !important;
    object-position: center center !important;
    margin: 0 !important;
    padding: 0 !important;
    border-radius: 10px;
    box-sizing: border-box !important;
}
.daily-asset-pair .asset-message-card {
    /* 문구 내용 높이가 전체 Grid 행 높이의 기준 */
    min-height: 0 !important;
    height: auto !important;
    overflow: visible;
    padding: 18px 14px 14px;
}

@media (max-width: 900px) {

    [data-testid="stHorizontalBlock"]:has(.asset-message-card) > [data-testid="stColumn"],
    [data-testid="stHorizontalBlock"]:has(.asset-message-card) > [data-testid="stColumn"] > div,
    [data-testid="stHorizontalBlock"]:has(.asset-message-card) > [data-testid="stColumn"] [data-testid="stVerticalBlock"] {
        height: auto !important;
        min-height: 0 !important;
    }

    .block-container {
        padding: 1.6rem 0.75rem 2rem;
    }

    .app-header {
        flex-direction: column;
        align-items: flex-start;
    }

    .app-title {
        font-size: 25px;
    }

    .status-badge {
        white-space: normal;
    }

    .metric-value {
        font-size: 20px;
    }

    .asset-card,
    .asset-message-card {
        height: auto;
        min-height: 320px;
    }

    .asset-image-card {
        height: auto;
        min-height: 320px;
    }

    .asset-image-card img {
        height: auto;
        min-height: 0;
        max-height: 380px;
    }
}

@media (max-width: 900px) {
    .daily-asset-pair {
        grid-template-columns: 1fr;
    }
    .daily-asset-pair .asset-image-card,
    .daily-asset-pair .asset-message-card {
        height: auto;
    }
    .daily-asset-pair .asset-image-card img {
        height: auto;
        max-height: none;
    }
}


/* V4.4.30 DESKTOP FINAL OVERRIDE: legacy selector 충돌 방지 */
@media (min-width: 901px) {
    .daily-asset-pair .asset-image-card {
        position: relative !important;
        overflow: hidden !important;
        padding: 0 !important;
        box-sizing: border-box !important;
    }
    .daily-asset-pair .asset-image-card > img {
        position: absolute !important;
        top: 20px !important;
        right: 20px !important;
        bottom: 20px !important;
        left: 20px !important;
        inset: 20px !important;
        width: calc(100% - 40px) !important;
        height: calc(100% - 40px) !important;
        min-width: 0 !important;
        min-height: 0 !important;
        max-width: calc(100% - 40px) !important;
        max-height: calc(100% - 40px) !important;
        object-fit: contain !important;
        object-position: center center !important;
        display: block !important;
        margin: 0 !important;
        padding: 0 !important;
        box-sizing: border-box !important;
    }
}


/* 일일실적 발송소재: MMS/RCS 카드 전환 시 좌우 박스 높이 동일 유지 */
.daily-asset-pair {
    --daily-asset-fixed-height: 430px;
    grid-auto-rows: var(--daily-asset-fixed-height);
    align-items: stretch;
}
.daily-asset-pair > .asset-card {
    box-sizing: border-box !important;
    height: var(--daily-asset-fixed-height) !important;
    min-height: var(--daily-asset-fixed-height) !important;
    max-height: var(--daily-asset-fixed-height) !important;
}
.daily-asset-pair > .asset-image-card {
    position: relative !important;
    overflow: hidden !important;
}
.daily-asset-pair > .asset-message-card {
    overflow-y: auto !important;
    overflow-x: hidden !important;
    overflow-wrap: anywhere;
}

</style>
    """,
    unsafe_allow_html=True,
)

GRADE_ORDER = ["핵심 상품", "우수 상품", "안정 상품", "관찰 상품", "부진 상품"]

def first_col(df: pd.DataFrame, names: Iterable[str]) -> str | None:
    for name in names:
        if name in df.columns:
            return name
    return None


def num(series: pd.Series) -> pd.Series:
    if series.dtype == object:
        series = (
            series.astype(str)
            .str.replace(",", "", regex=False)
            .str.replace("%", "", regex=False)
            .replace({"-": "0", "nan": "0", "None": "0", "": "0"})
        )
    return pd.to_numeric(series, errors="coerce").fillna(0)


def safe_div(a, b):
    return a / b.replace(0, pd.NA)


def fmt_num(v) -> str:
    return f"{int(round(float(v))):,}"


def fmt_pct(v) -> str:
    return f"{float(v) * 100:.1f}%"


def compact_money(v: float) -> str:
    v = float(v)
    if abs(v) >= 10_000_000:
        return f"{v/10_000_000:.1f}천만원"
    if abs(v) >= 1_000_000:
        return f"{v/1_000_000:.1f}백만원"
    if abs(v) >= 10_000:
        return f"{v/10_000:.1f}만원"
    return f"{int(v):,}원"


def stable_variant(key: str, options: list[str]) -> str:
    """동일 상품·조건에서는 같은 문장을 유지하면서 표현 반복을 줄입니다."""
    if not options:
        return ""
    score = sum((idx + 1) * ord(ch) for idx, ch in enumerate(str(key)))
    return options[score % len(options)]

def product_grade(amount: float) -> str:
    if amount < 1_000_000:
        return "부진 상품"
    if amount < 2_000_000:
        return "관찰 상품"
    if amount < 3_000_000:
        return "안정 상품"
    if amount < 5_000_000:
        return "우수 상품"
    return "핵심 상품"


def parse_yyyymmdd_date(series: pd.Series) -> pd.Series:
    """20260716·260716 같은 숫자/문자 날짜와 일반 날짜를 안전하게 변환합니다."""
    text = series.astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
    compact8_mask = text.str.fullmatch(r"\d{8}")
    compact6_mask = text.str.fullmatch(r"\d{6}")
    parsed = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    parsed.loc[compact8_mask] = pd.to_datetime(
        text.loc[compact8_mask], format="%Y%m%d", errors="coerce"
    )
    parsed.loc[compact6_mask] = pd.to_datetime(
        text.loc[compact6_mask], format="%y%m%d", errors="coerce"
    )
    other_mask = ~(compact8_mask | compact6_mask)
    parsed.loc[other_mask] = pd.to_datetime(
        series.loc[other_mask], errors="coerce"
    )
    return parsed


def parse_year_day_date(year_series: pd.Series, day_series: pd.Series) -> pd.Series:
    """소재 시트의 연도+일자를 실제 발송일로 결합합니다."""
    parsed = pd.Series(pd.NaT, index=day_series.index, dtype="datetime64[ns]")
    for idx, (year_value, day_value) in zip(day_series.index, zip(year_series, day_series)):
        year_text = re.sub(r"\D", "", str(year_value) if pd.notna(year_value) else "")
        try:
            year = int(year_text[:4])
        except (TypeError, ValueError):
            year = 0
        if year < 1900 or year > 2200:
            continue

        if isinstance(day_value, (pd.Timestamp, datetime)) and not pd.isna(day_value):
            day_ts = pd.Timestamp(day_value)
            parsed.loc[idx] = pd.Timestamp(year=year, month=day_ts.month, day=day_ts.day)
            continue

        day_text = str(day_value).strip() if pd.notna(day_value) else ""
        day_text = re.sub(r"\.0+$", "", day_text)
        if not day_text or day_text.lower() in {"nan", "nat", "none"}:
            continue
        digits = re.sub(r"\D", "", day_text)
        candidate = pd.NaT
        if len(digits) == 8:
            candidate = pd.to_datetime(digits, format="%Y%m%d", errors="coerce")
        elif len(digits) == 6:
            candidate = pd.to_datetime(digits, format="%y%m%d", errors="coerce")
        elif 1 <= len(digits) <= 4 and re.fullmatch(r"\d+(?:\.0+)?", day_text):
            mmdd = digits.zfill(4)
            candidate = pd.to_datetime(f"{year}{mmdd}", format="%Y%m%d", errors="coerce")
        else:
            cleaned = (
                day_text.replace("년", "-").replace("월", "-").replace("일", "")
                .replace("/", "-").replace(".", "-")
            )
            candidate = pd.to_datetime(f"{year}-{cleaned}", errors="coerce")
        if pd.notna(candidate):
            parsed.loc[idx] = pd.Timestamp(candidate).normalize()
    return parsed


def normalize_product(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    date_col = first_col(d, ["발송일", "날짜", "일자"])
    if date_col is None:
        raise ValueError("상품 시트에서 발송일/날짜/일자 열을 찾을 수 없습니다.")
    d["_date"] = parse_yyyymmdd_date(d[date_col])
    d = d[d["_date"].notna()].copy()
    time_col = first_col(d, ["시간대", "발송시간", "시간"])
    d["시간대"] = d[time_col].map(_v4482_time_key) if time_col else ""
    for c in [
        "정상가", "멤버십혜택가", "할인율", "전시순서", "주문건수", "주문수량",
        "주문금액", "발송일 최저가", "상품쿠폰미적용", "상품쿠폰적용(5000)",
        "상품쿠폰적용(3000)", "상품쿠폰적용(나머지)",
    ]:
        if c in d.columns:
            d[c] = num(d[c])
    d["_year"] = d["_date"].dt.year.astype(int)
    d["_month"] = d["_date"].dt.month.astype(int)
    return d


def normalize_overall_performance(df: pd.DataFrame | None) -> pd.DataFrame:
    """구글시트/엑셀 '전체실적' 탭을 정규화합니다.

    필수 컬럼: 일자 / 주문금액
    - 일자: 20260813 같은 YYYYMMDD 숫자·문자 또는 일반 날짜
    - 주문금액: 일자별 전체 주문금액
    """
    if df is None or df.empty:
        return pd.DataFrame(columns=["일자", "주문금액", "_date"])

    d = df.copy()
    date_col = first_col(d, ["일자", "날짜", "발생일", "주문일", "주문일자"])
    amount_col = first_col(d, ["주문금액", "전체 주문금액", "전체주문금액", "매출", "매출액"])
    if date_col is None or amount_col is None:
        return pd.DataFrame(columns=["일자", "주문금액", "_date"])

    out = pd.DataFrame()
    out["일자"] = d[date_col]
    out["_date"] = parse_yyyymmdd_date(d[date_col]).dt.normalize()
    amount = d[amount_col]
    if amount.dtype == object:
        amount = (
            amount.astype(str)
            .str.replace(",", "", regex=False)
            .str.replace("원", "", regex=False)
            .replace({"-": "0", "nan": "0", "None": "0", "": "0"})
        )
    out["주문금액"] = pd.to_numeric(amount, errors="coerce").fillna(0)
    return out[out["_date"].notna()].reset_index(drop=True)


def _normalize_response_percent(series: pd.Series) -> pd.Series:
    """96.0 / 96.0% / 0.96 형식을 모두 0~1 비율로 정규화합니다."""
    values = num(series).astype(float)
    return values.where(values.abs() <= 1, values / 100.0)


def _normalize_campaign_text(series: pd.Series) -> pd.Series:
    return (
        series.fillna("").astype(str).str.strip()
        .str.replace(r"\\_", "_", regex=True)
    )


def normalize_material_age_raw(df: pd.DataFrame | None) -> pd.DataFrame:
    """'소재연령로우' 탭을 원본 수치 중심으로 정규화합니다."""
    cols = [
        "캠페인명", "발송일", "시간대", "성별", "연령", "발송건수", "성공건수",
        "성공률", "클릭수", "CTR", "클릭수(Uniq)", "CTR(Uniq)", "_date",
    ]
    if df is None or df.empty:
        return pd.DataFrame(columns=cols)
    d = df.copy()
    cmap = {
        "캠페인명": first_col(d, ["캠페인명", "캠페인", "Campaign", "campaign"]),
        "발송일": first_col(d, ["발송일", "일자", "날짜"]),
        "시간대": first_col(d, ["시간대", "발송시간", "시간"]),
        "성별": first_col(d, ["성별", "Gender", "gender"]),
        "연령": first_col(d, ["연령", "연령대", "Age", "age"]),
        "발송건수": first_col(d, ["발송건수", "총 발송 건수", "발송 건수"]),
        "성공건수": first_col(d, ["성공건수", "발송 성공 건수", "성공 건수"]),
        "성공률": first_col(d, ["성공률", "발송성공률", "발송 성공률"]),
        "클릭수": first_col(d, ["클릭수", "클릭 수"]),
        "CTR": first_col(d, ["CTR", "반응율"]),
        "클릭수(Uniq)": first_col(d, ["클릭수(Uniq)", "클릭 수(Uniq)", "클릭수(uniq)", "클릭 수(uniq)"]),
        "CTR(Uniq)": first_col(d, ["CTR(Uniq)", "CTR(uniq)", "반응율(uniq)", "반응율(Uniq)"]),
    }
    if cmap["발송일"] is None:
        return pd.DataFrame(columns=cols)
    out = pd.DataFrame(index=d.index)
    for key in ["캠페인명", "발송일", "시간대", "성별", "연령"]:
        src = cmap.get(key)
        out[key] = d[src] if src else ""
    out["캠페인명"] = _normalize_campaign_text(out["캠페인명"])
    out["성별"] = (
        out["성별"].fillna("").astype(str).str.strip()
        .replace({"남자": "남성", "남": "남성", "여자": "여성", "여": "여성"})
    )
    out["연령"] = out["연령"].fillna("").astype(str).str.strip()
    out["시간대"] = out["시간대"].fillna("").astype(str).str.strip()
    out["_date"] = parse_yyyymmdd_date(out["발송일"]).dt.normalize()
    for key in ["발송건수", "성공건수", "클릭수", "클릭수(Uniq)"]:
        src = cmap.get(key)
        out[key] = num(d[src]) if src else 0
    for key in ["성공률", "CTR", "CTR(Uniq)"]:
        src = cmap.get(key)
        out[key] = _normalize_response_percent(d[src]) if src else 0.0
    valid = out["_date"].notna() & out["연령"].ne("")
    valid &= ~out["연령"].str.contains(r"합계|총\s*합계", regex=True, na=False)
    return out.loc[valid, cols].reset_index(drop=True)


def normalize_material_region_raw(df: pd.DataFrame | None) -> pd.DataFrame:
    """'소재지역로우' 탭을 원본 수치 중심으로 정규화합니다."""
    cols = [
        "캠페인명", "발송일", "시간대", "시도", "시군구", "발송건수", "성공건수",
        "성공률", "클릭수", "CTR", "클릭수(Uniq)", "CTR(Uniq)", "_date",
    ]
    if df is None or df.empty:
        return pd.DataFrame(columns=cols)
    d = df.copy()
    cmap = {
        "캠페인명": first_col(d, ["캠페인명", "캠페인", "Campaign", "campaign"]),
        "발송일": first_col(d, ["발송일", "일자", "날짜"]),
        "시간대": first_col(d, ["시간대", "발송시간", "시간"]),
        "시도": first_col(d, ["시도", "광역시도", "지역1"]),
        "시군구": first_col(d, ["시군구", "지역", "지역2", "구군"]),
        "발송건수": first_col(d, ["발송건수", "총 발송 건수", "발송 건수"]),
        "성공건수": first_col(d, ["성공건수", "발송 성공 건수", "성공 건수"]),
        "성공률": first_col(d, ["성공률", "발송성공률", "발송 성공률"]),
        "클릭수": first_col(d, ["클릭수", "클릭 수"]),
        "CTR": first_col(d, ["CTR", "반응율"]),
        "클릭수(Uniq)": first_col(d, ["클릭수(Uniq)", "클릭 수(Uniq)", "클릭수(uniq)", "클릭 수(uniq)"]),
        "CTR(Uniq)": first_col(d, ["CTR(Uniq)", "CTR(uniq)", "반응율(uniq)", "반응율(Uniq)"]),
    }
    if cmap["발송일"] is None:
        return pd.DataFrame(columns=cols)
    out = pd.DataFrame(index=d.index)
    for key in ["캠페인명", "발송일", "시간대", "시도", "시군구"]:
        src = cmap.get(key)
        out[key] = d[src] if src else ""
    out["캠페인명"] = _normalize_campaign_text(out["캠페인명"])
    for key in ["시간대", "시도", "시군구"]:
        out[key] = out[key].fillna("").astype(str).str.strip()
    out["_date"] = parse_yyyymmdd_date(out["발송일"]).dt.normalize()
    for key in ["발송건수", "성공건수", "클릭수", "클릭수(Uniq)"]:
        src = cmap.get(key)
        out[key] = num(d[src]) if src else 0
    for key in ["성공률", "CTR", "CTR(Uniq)"]:
        src = cmap.get(key)
        out[key] = _normalize_response_percent(d[src]) if src else 0.0
    valid = out["_date"].notna()
    valid &= ~out["시군구"].str.contains(r"합계|총\s*합계", regex=True, na=False)
    return out.loc[valid, cols].reset_index(drop=True)

def normalize_send(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    year_col = first_col(d, ["연도", "년도", "Year", "year"])
    day_col = first_col(d, ["일자"])
    date_col = first_col(d, ["발송일", "날짜", "발송일시2"])
    if year_col and day_col:
        d["_date"] = parse_year_day_date(d[year_col], d[day_col])
    elif date_col:
        d["_date"] = parse_yyyymmdd_date(d[date_col])
    else:
        raise ValueError("소재 시트에서 연도/일자 또는 발송일 열을 찾을 수 없습니다.")
    d = d[d["_date"].notna()].copy()
    time_col = first_col(d, ["시간대", "발송시간", "시간"])
    d["시간대"] = d[time_col].map(_v4482_time_key) if time_col else ""
    for c in [
        "상품수", "URL", "총 발송 건수", "발송 성공 건수",
        "클릭 수", "클릭 수(uniq)", "반응율", "반응율(uniq)",
        "주문건수", "주문수량", "주문금액", "객단가",
        "클릭>구매 전환율", "발송>구매 전환율", "SPM",
    ]:
        if c in d.columns:
            d[c] = num(d[c])
    d["_year"] = d["_date"].dt.year.astype(int)
    d["_month"] = d["_date"].dt.month.astype(int)
    return d


def _message_header_key(value) -> str:
    """구글시트/엑셀 문구 헤더의 공백·줄바꿈·BOM 차이를 제거합니다."""
    return re.sub(r"[\s_\-\u200b\ufeff]+", "", str(value or "")).casefold()


def _message_date_key(value) -> str:
    """문구 시트 날짜(일반날짜/20261207/2026.12.07/엑셀일련번호)를 YYYY-MM-DD로 통일."""
    from datetime import date as _date_type
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    if isinstance(value, (datetime, _date_type, pd.Timestamp)):
        return pd.Timestamp(value).strftime("%Y-%m-%d")
    raw = str(value).strip().strip("\"'").strip()
    if not raw or raw.casefold() in {"nan", "none", "nat", "-"}:
        return ""
    raw = re.sub(r"\.0+$", "", raw) if re.fullmatch(r"\d{5,8}\.0+", raw) else raw
    if re.fullmatch(r"\d{8}", raw):
        parsed = pd.to_datetime(raw, format="%Y%m%d", errors="coerce")
    elif re.fullmatch(r"\d{6}", raw):
        parsed = pd.to_datetime(raw, format="%y%m%d", errors="coerce")
    elif re.fullmatch(r"\d{5}", raw) and 20000 < int(raw) < 80000:
        parsed = pd.Timestamp("1899-12-30") + pd.Timedelta(days=int(raw))
    else:
        # 한국어/구글시트 내보내기 날짜 표기까지 처리합니다.
        normalized = (raw.replace("년", "-").replace("월", "-")
                      .replace("일", "").replace("/", "-").replace(".", "-"))
        parsed = pd.to_datetime(normalized, errors="coerce")
    if pd.isna(parsed) or not (2000 <= parsed.year <= 2200):
        return ""
    return parsed.strftime("%Y-%m-%d")


def _message_time_key(value) -> str:
    """문구 시간대 '11:30', '오후 4시', '16.00', 엑셀시간, 1/2회차를 통일."""
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    raw = str(value).strip()
    if not raw or raw.casefold() in {"nan", "none", "nat", "-"}:
        return ""
    # 과거 문구 시트의 1·2 회차 기재 (정규 발송시각 11:30/16:00).
    if raw in {"1", "1.0", "01", "1회", "1회차", "오전"}:
        return "11:30"
    if raw in {"2", "2.0", "02", "2회", "2회차", "오후"}:
        return "16:00"
    dot_clock = re.fullmatch(r"(\d{1,2})\.(\d{2})", raw)
    if dot_clock:
        h, m = map(int, dot_clock.groups())
        if 0 <= h < 24 and 0 <= m < 60:
            return f"{h:02d}:{m:02d}"
    if "오전" in raw or "오후" in raw:
        found = re.search(r"(\d{1,2})\s*(?:[:시]\s*(\d{1,2}))?", raw)
        if found:
            h, m = int(found.group(1)), int(found.group(2) or 0)
            if 1 <= h <= 12 and 0 <= m < 60:
                h = (h % 12) + (12 if "오후" in raw else 0)
                return f"{h:02d}:{m:02d}"
    return _v4482_time_key(value)


def normalize_message(df: pd.DataFrame | None) -> pd.DataFrame:
    """문구 시트 8개 열을 원본 이미지와 독립적으로 보존·정규화합니다.

    발송일 / 시간대 / MMS캠페인명 / MMS문구 /
    RCS캠페인명 / RCS문구1 / RCS문구2 / RCS문구3
    """
    columns = [
        "캠페인명", "발송일", "시간대", "MMS캠페인명", "MMS문구",
        "RCS캠페인명", "RCS문구1", "RCS문구2", "RCS문구3",
        "_msg_date", "_msg_time", "_msg_material",
    ]
    if df is None or df.empty:
        return pd.DataFrame(columns=columns)
    d = df.copy()
    header_lookup = {_message_header_key(col): col for col in d.columns}
    def pick(*names):
        for name in names:
            if _message_header_key(name) in header_lookup:
                return header_lookup[_message_header_key(name)]
        return None
    date_col = pick("발송일", "날짜", "일자")
    time_col = pick("시간대", "발송시간", "발송시각", "시간")
    if date_col is None or time_col is None:
        return pd.DataFrame(columns=columns)

    source = {
        "MMS캠페인명": pick("MMS캠페인명", "캠페인명", "캠페인"),
        "MMS문구": pick("MMS문구", "발송문구", "문구"),
        "RCS캠페인명": pick("RCS캠페인명"),
        "RCS문구1": pick("RCS문구1", "RCS카드1문구", "RCS문구01", "RCS본문1"),
        "RCS문구2": pick("RCS문구2", "RCS카드2문구", "RCS문구02", "RCS본문2"),
        "RCS문구3": pick("RCS문구3", "RCS카드3문구", "RCS문구03", "RCS본문3"),
    }
    out = pd.DataFrame(index=d.index)
    out["발송일"] = d[date_col]
    out["시간대"] = d[time_col]
    for name, col in source.items():
        out[name] = d[col].map(clean_mms_message) if col is not None else ""
    out["캠페인명"] = out["MMS캠페인명"].where(out["MMS캠페인명"].ne(""), out["RCS캠페인명"])
    out["_msg_date"] = out["발송일"].map(_message_date_key)
    out["_msg_time"] = out["시간대"].map(_message_time_key)
    material_col = pick("소재", "소재명")
    out["_msg_material"] = d[material_col].map(clean_mms_message) if material_col is not None else ""
    has_content = out[["MMS문구", "RCS문구1", "RCS문구2", "RCS문구3"]].ne("").any(axis=1)
    out = out.loc[out["_msg_date"].ne("") & has_content]
    # 시간대가 잘못 변환되더라도 원본 날짜/문구는 삭제하지 않고 연결 단계에서 진단합니다.
    out = out.drop_duplicates(subset=[
        "_msg_date", "_msg_time", "_msg_material", "MMS캠페인명", "RCS캠페인명",
        "MMS문구", "RCS문구1", "RCS문구2", "RCS문구3",
    ], keep="last")
    return out[columns].reset_index(drop=True)

def normalize_lowest(df: pd.DataFrame | None) -> pd.DataFrame:
    """선택적인 '최저가' 시트를 정규화합니다."""
    if df is None or df.empty:
        return pd.DataFrame()

    d = df.copy()
    for c in ["쇼라코드", "알파코드"]:
        if c in d.columns:
            d[c] = d[c].astype(str).str.replace(".0", "", regex=False).str.strip()

    date_col = first_col(d, ["발송일", "날짜", "일자"])
    if date_col:
        d["_date"] = parse_yyyymmdd_date(d[date_col])

    for c in [
        "네이버 최저가", "최저가", "비교가", "네이버가",
        "멤버십혜택가", "가격차이"
    ]:
        if c in d.columns:
            d[c] = num(d[c])

    price_col = first_col(d, ["네이버 최저가", "최저가", "네이버가", "비교가"])
    if price_col and price_col != "최저가":
        d = d.rename(columns={price_col: "최저가"})

    return d



def normalize_schedule_exclusion_rules(df: pd.DataFrame | None) -> pd.DataFrame:
    """'편성제외규칙' 탭을 자동 편성용 규칙으로 정규화합니다.

    필수 컬럼: 구분 / 조건값 / 제외타겟 / 비고
    - 구분: 키워드 또는 상품번호
    - 조건값: 상품명 포함 키워드 또는 쇼라/알파 상품번호
    - 제외타겟: 남성 / 여성 / 전체
    """
    cols = ["구분", "조건값", "제외타겟", "비고"]
    if df is None or df.empty:
        return pd.DataFrame(columns=cols)

    d = df.copy()
    for col in cols:
        if col not in d.columns:
            d[col] = ""
    d = d[cols].copy()
    for col in cols:
        d[col] = d[col].fillna("").astype(str).str.strip()

    d["구분"] = d["구분"].replace({
        "키워드규칙": "키워드",
        "상품": "상품번호",
        "상품코드": "상품번호",
        "코드": "상품번호",
    })
    d["제외타겟"] = d["제외타겟"].map(
        lambda value: "여성" if "여성" in str(value) else ("남성" if "남성" in str(value) else ("전체" if "전체" in str(value) else ""))
    )

    number_mask = d["구분"].eq("상품번호")
    d.loc[number_mask, "조건값"] = d.loc[number_mask, "조건값"].map(clean_identifier_value)
    return d[
        d["구분"].isin(["키워드", "상품번호"])
        & d["조건값"].ne("")
        & d["제외타겟"].isin(["남성", "여성", "전체"])
    ].drop_duplicates(["구분", "조건값", "제외타겟"], keep="last").reset_index(drop=True)



def normalize_operation_issues(df: pd.DataFrame | None) -> pd.DataFrame:
    """구글시트/엑셀 '운영이슈' 탭을 일일실적 인사이트용으로 정규화합니다."""
    cols = ["이슈유형","발송일","기준알파코드","기준쇼라코드","기존알파코드","기존쇼라코드","이슈내용"]
    if df is None or df.empty:
        return pd.DataFrame(columns=cols + ["_date"])
    d = df.copy()
    for c in cols:
        if c not in d.columns:
            d[c] = ""
    d = d[cols].copy()
    d["_date"] = parse_yyyymmdd_date(d["발송일"]).dt.normalize()
    for c in ["기준알파코드","기준쇼라코드","기존알파코드","기존쇼라코드"]:
        d[c] = d[c].map(clean_identifier_value)
    for c in ["이슈유형","이슈내용"]:
        d[c] = d[c].fillna("").astype(str).str.strip()
    return d[d["_date"].notna() & d["이슈유형"].ne("")].reset_index(drop=True)


def get_sheet_operation_issue(row: pd.Series) -> dict:
    """발송일 + 기준 알파/쇼라코드로 운영이슈 시트의 이슈를 찾습니다."""
    issues = st.session_state.get("operation_issues")
    if issues is None or not isinstance(issues, pd.DataFrame) or issues.empty:
        return {}
    dt = pd.to_datetime(row.get("_date"), errors="coerce")
    if pd.isna(dt):
        return {}
    alpha = clean_identifier_value(row.get("알파코드", ""))
    shora = clean_identifier_value(row.get("쇼라코드", ""))
    m = issues["_date"].eq(dt.normalize())
    if alpha:
        m &= issues["기준알파코드"].eq(alpha)
    elif shora:
        m &= issues["기준쇼라코드"].eq(shora)
    else:
        return {}
    if shora:
        exact = m & issues["기준쇼라코드"].eq(shora)
        if exact.any():
            m = exact
    hit = issues[m]
    if hit.empty:
        return {}
    r = hit.iloc[-1]
    typ = str(r.get("이슈유형","")).strip()
    memo = str(r.get("이슈내용","")).strip()
    old_a = clean_identifier_value(r.get("기존알파코드",""))
    old_s = clean_identifier_value(r.get("기존쇼라코드",""))
    if typ == "코드 변경":
        detail = f"(기존) 알파:{old_a or '-'} 쇼라:{old_s or '-'}"
        display = f"이슈: 코드 변경 / {detail}"
    else:
        display = f"이슈: {typ}" + (f" / {memo}" if memo else "")
    return {
        "유형": [typ] if typ else [],
        "메모": memo,
        "표시문구": display,
        "기존알파코드": old_a,
        "기존쇼라코드": old_s,
        "source": "운영이슈 시트",
    }


def get_effective_issue(row: pd.Series) -> dict:
    """운영이슈 시트에서 해당 발송 건의 이슈를 조회합니다."""
    return get_sheet_operation_issue(row)


def normalize_promotion(df: pd.DataFrame | None) -> pd.DataFrame:
    """로우 프로모션 시트의 프로모션명·시작일·종료일을 정규화합니다."""
    if df is None or df.empty:
        return pd.DataFrame(columns=["프로모션명", "_start_date", "_end_date", "스킴"])
    d = df.copy()
    name_col = first_col(d, ["프로모션명", "프로모션", "행사명", "기획전명", "보답프로그램"])
    start_col = first_col(d, ["시작일", "시작일자", "발송일", "날짜", "일자"])
    end_col = first_col(d, ["종료일", "종료일자"])
    if name_col is None or start_col is None:
        return pd.DataFrame(columns=["프로모션명", "_start_date", "_end_date", "스킴"])
    out = pd.DataFrame()
    out["프로모션명"] = d[name_col].fillna("").astype(str).str.strip()
    out["_start_date"] = parse_yyyymmdd_date(d[start_col]).dt.normalize()
    out["_end_date"] = parse_yyyymmdd_date(d[end_col]).dt.normalize() if end_col else out["_start_date"]
    out["_end_date"] = out["_end_date"].fillna(out["_start_date"])
    scheme_col = first_col(d, ["스킴", "혜택", "프로모션 스킴"])
    out["스킴"] = d[scheme_col].fillna("").astype(str).str.strip() if scheme_col else ""
    return out[out["프로모션명"].ne("") & out["_start_date"].notna()].reset_index(drop=True)


def promotion_name_for_date(date_value, promotions: pd.DataFrame) -> str:
    date_value = pd.to_datetime(date_value, errors="coerce")
    if promotions is None or promotions.empty or pd.isna(date_value):
        return "-"
    day = date_value.normalize()
    matched = promotions[(promotions["_start_date"] <= day) & (promotions["_end_date"] >= day)]
    if matched.empty:
        return "-"
    return str(matched.iloc[-1]["프로모션명"]).strip() or "-"


def apply_promotion_periods(products: pd.DataFrame, promotions: pd.DataFrame) -> pd.DataFrame:
    out = products.copy()
    out["프로모션명"] = out["_date"].map(lambda value: promotion_name_for_date(value, promotions))
    return out


@st.cache_data(show_spinner=False)
def load_excel_bytes(file_bytes: bytes):
    workbook = pd.ExcelFile(io.BytesIO(file_bytes))
    product = pd.read_excel(workbook, sheet_name="상품")
    send = pd.read_excel(workbook, sheet_name="소재")
    lowest = (
        pd.read_excel(workbook, sheet_name="최저가")
        if "최저가" in workbook.sheet_names
        else pd.DataFrame()
    )
    messages = (
        pd.read_excel(workbook, sheet_name="문구")
        if "문구" in workbook.sheet_names
        else pd.DataFrame()
    )
    promotion_sheet = "로우 프로모션" if "로우 프로모션" in workbook.sheet_names else ("프로모션" if "프로모션" in workbook.sheet_names else None)
    promotions = pd.read_excel(workbook, sheet_name=promotion_sheet) if promotion_sheet else pd.DataFrame()
    operation_issues = (
        pd.read_excel(workbook, sheet_name="운영이슈")
        if "운영이슈" in workbook.sheet_names
        else pd.DataFrame()
    )
    schedule_exclusion_rules = (
        pd.read_excel(workbook, sheet_name="편성제외규칙")
        if "편성제외규칙" in workbook.sheet_names
        else pd.DataFrame()
    )
    overall_sheet = "전체실적" if "전체실적" in workbook.sheet_names else ("전체 실적" if "전체 실적" in workbook.sheet_names else None)
    overall_performance = pd.read_excel(workbook, sheet_name=overall_sheet) if overall_sheet else pd.DataFrame()
    material_age_raw = pd.read_excel(workbook, sheet_name="소재연령로우") if "소재연령로우" in workbook.sheet_names else pd.DataFrame()
    material_region_raw = pd.read_excel(workbook, sheet_name="소재지역로우") if "소재지역로우" in workbook.sheet_names else pd.DataFrame()
    normalized_promotions = normalize_promotion(promotions)
    normalized_products = apply_promotion_periods(normalize_product(product), normalized_promotions)
    return (
        normalized_products,
        normalize_send(send),
        normalize_lowest(lowest),
        normalize_message(messages),
        normalized_promotions,
        normalize_operation_issues(operation_issues),
        normalize_schedule_exclusion_rules(schedule_exclusion_rules),
        normalize_overall_performance(overall_performance),
        normalize_material_age_raw(material_age_raw),
        normalize_material_region_raw(material_region_raw),
    )

def extract_google_sheet_id(url: str) -> str:
    match = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", url)
    if not match:
        raise ValueError("구글시트 주소에서 문서 ID를 찾을 수 없습니다.")
    return match.group(1)


def google_requests_get(url: str, **kwargs):
    """
    Google 요청은 먼저 정상 SSL 검증으로 시도합니다.
    회사망 자체 서명 인증서 오류가 발생할 때만 검증 없이 한 번 재시도합니다.
    """
    try:
        return requests.get(url, **kwargs)
    except requests.exceptions.SSLError:
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        retry_kwargs = dict(kwargs)
        retry_kwargs["verify"] = False
        return requests.get(url, **retry_kwargs)

def read_google_csv(sheet_id: str, sheet_name: str) -> pd.DataFrame:
    csv_url = (
        f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq"
        f"?tqx=out:csv&sheet={requests.utils.quote(sheet_name)}"
    )
    response = google_requests_get(csv_url, timeout=30)
    response.raise_for_status()
    text = response.text
    if text.lstrip().lower().startswith("<!doctype html") or "<html" in text[:300].lower():
        raise PermissionError(
            f"'{sheet_name}' 탭을 불러오지 못했습니다. "
            "구글시트 공유 권한을 '링크가 있는 모든 사용자/뷰어'로 설정해주세요."
        )
    return pd.read_csv(io.StringIO(text))


@st.cache_data(ttl=300, show_spinner=False)
def load_google_sheet(url: str):
    """구글시트를 불러오고 5분간 캐시합니다."""
    sheet_id = extract_google_sheet_id(url)
    errors = []

    # 1차: 전체 문서를 XLSX로 내보내기
    try:
        export_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=xlsx"
        response = google_requests_get(
            export_url,
            timeout=45,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        response.raise_for_status()
        content_type = response.headers.get("content-type", "").lower()
        if "text/html" not in content_type and response.content[:2] == b"PK":
            return load_excel_bytes(response.content)
        errors.append("전체 XLSX 내보내기 응답이 엑셀 파일이 아니었습니다.")
    except Exception as exc:
        errors.append(
            "전체 XLSX 내보내기 실패: "
            f"{exc}"
        )

    # 2차: 상품/소재 탭을 각각 CSV로 불러오기
    try:
        product = read_google_csv(sheet_id, "상품")
        send = read_google_csv(sheet_id, "소재")
        try:
            lowest = read_google_csv(sheet_id, "최저가")
        except Exception:
            lowest = pd.DataFrame()
        try:
            messages = read_google_csv(sheet_id, "문구")
        except Exception:
            messages = pd.DataFrame()
        try:
            promotions_raw = read_google_csv(sheet_id, "로우 프로모션")
        except Exception:
            try:
                promotions_raw = read_google_csv(sheet_id, "프로모션")
            except Exception:
                promotions_raw = pd.DataFrame()
        try:
            operation_issues_raw = read_google_csv(sheet_id, "운영이슈")
        except Exception:
            operation_issues_raw = pd.DataFrame()
        try:
            schedule_exclusion_rules_raw = read_google_csv(sheet_id, "편성제외규칙")
        except Exception:
            schedule_exclusion_rules_raw = pd.DataFrame()
        try:
            overall_performance_raw = read_google_csv(sheet_id, "전체실적")
        except Exception:
            try:
                overall_performance_raw = read_google_csv(sheet_id, "전체 실적")
            except Exception:
                overall_performance_raw = pd.DataFrame()
        try:
            material_age_raw = read_google_csv(sheet_id, "소재연령로우")
        except Exception:
            material_age_raw = pd.DataFrame()
        try:
            material_region_raw = read_google_csv(sheet_id, "소재지역로우")
        except Exception:
            material_region_raw = pd.DataFrame()
        normalized_promotions = normalize_promotion(promotions_raw)
        normalized_products = apply_promotion_periods(normalize_product(product), normalized_promotions)
        return (
            normalized_products,
            normalize_send(send),
            normalize_lowest(lowest),
            normalize_message(messages),
            normalized_promotions,
            normalize_operation_issues(operation_issues_raw),
            normalize_schedule_exclusion_rules(schedule_exclusion_rules_raw),
            normalize_overall_performance(overall_performance_raw),
            normalize_material_age_raw(material_age_raw),
            normalize_material_region_raw(material_region_raw),
        )
    except Exception as exc:
        errors.append(f"상품·소재 CSV 불러오기 실패: {exc}")

    raise RuntimeError(" / ".join(errors))

def sync_google_sheet(url: str, force: bool = False):
    """자동 또는 수동으로 구글시트를 세션 데이터에 반영합니다."""
    if force:
        load_google_sheet.clear()

    products, sends, lowest, messages, promotions, operation_issues, schedule_exclusion_rules, overall_performance, material_age_raw, material_region_raw = load_google_sheet(url)
    st.session_state.products = products
    st.session_state.sends = sends
    st.session_state.lowest = lowest
    st.session_state.messages = messages
    st.session_state.promotions = promotions
    st.session_state.operation_issues = operation_issues
    st.session_state.schedule_exclusion_rules = schedule_exclusion_rules
    st.session_state.overall_performance = overall_performance
    st.session_state.material_age_raw = material_age_raw
    st.session_state.material_region_raw = material_region_raw
    # 데이터/편성제외규칙이 갱신되면 이전 자동 편성 결과가 최신 규칙처럼 보이지 않도록 초기화합니다.
    st.session_state.schedule_result = pd.DataFrame()
    st.session_state.schedule_detail_map = {}
    st.session_state.source_name = "구글시트 자동연동"
    sync_time = datetime.now()
    st.session_state.synced_at = sync_time
    st.session_state.data_version = f"google:{sync_time.isoformat(timespec='microseconds')}"
    st.session_state.google_sync_error = None

def aggregate_send(
    data: pd.DataFrame,
    mode: str,
    products: pd.DataFrame | None = None,
) -> pd.DataFrame:
    d = data.copy()
    if d.empty:
        return pd.DataFrame()

    if mode == "Monthly":
        d["_label"] = d["_date"].dt.strftime("%Y-%m")
        d["_sort1"] = d["_date"].dt.year
        d["_sort2"] = d["_date"].dt.month
    elif mode == "Weekly":
        d["_label"] = d["주차"].astype(str)
        d["_sort1"] = d["_date"].dt.year
        d["_sort2"] = pd.to_numeric(
            d["_label"].str.extract(r"(\d+)")[0], errors="coerce"
        ).fillna(0)
    else:
        # 일별 표의 구분과 그래프 X축을 실제 일자로 명확하게 표시
        d["_label"] = d["_date"].dt.strftime("%Y-%m-%d")
        d["_sort1"] = d["_date"].dt.year
        d["_sort2"] = d["_date"].dt.dayofyear

    # 주차명은 연도가 달라도 동일하게 반복될 수 있으므로 연도까지 포함해 집계합니다.
    # 월별·일별은 라벨 자체에 연도가 포함되어 있어 기존 라벨을 그대로 사용합니다.
    d["_aggregate_key"] = (
        d["_sort1"].astype("Int64").astype(str) + "|" + d["_label"].astype(str)
        if mode == "Weekly" else d["_label"].astype(str)
    )

    send_col = first_col(d, ["발송 성공 건수", "총 발송 건수"])
    click_col = first_col(d, ["클릭 수(uniq)", "클릭 수"])
    d["_send_run_key"] = _send_run_key_series(d)

    # 홈 URL: v1/v2 캠페인 URL을 더하되 동일 발송·동일 버전의 타겟 분할행은 중복 계산하지 않습니다.
    # 상품수는 기존처럼 발송 회차당 최대값을 사용합니다.
    for metric in ["상품수", "URL"]:
        metric_values = d[metric] if metric in d.columns else pd.Series(0, index=d.index)
        d[metric] = pd.to_numeric(metric_values, errors="coerce").fillna(0)
    campaign_names = d["캠페인명"] if "캠페인명" in d.columns else pd.Series("", index=d.index)
    url_versions = campaign_names.fillna("").astype(str).map(_daily_campaign_variant).replace("", "기본")
    url_channels = _weekly_kpi_channel_series(d).reindex(d.index).fillna("MMS")
    d["_url_variant"] = url_channels.astype(str) + "|" + url_versions.astype(str)
    # v1=1, v2=2면 회차 URL=3 (기존 MAX=2 오류 방지).
    url_per_run = (
        d.groupby(["_aggregate_key", "_send_run_key", "_url_variant"], as_index=False, dropna=False)
        .agg(URL=("URL", "max"))
        .groupby(["_aggregate_key", "_send_run_key"], as_index=False, dropna=False)
        .agg(URL=("URL", "sum"))
    )
    product_per_run = (
        d.groupby(["_aggregate_key", "_send_run_key"], as_index=False, dropna=False)
        .agg(상품수=("상품수", "max"))
    )
    run_counts = (
        product_per_run.merge(url_per_run, on=["_aggregate_key", "_send_run_key"], how="left")
        .groupby("_aggregate_key", as_index=False, dropna=False)
        .agg(상품수=("상품수", "sum"), URL=("URL", "sum"))
    )

    # 상품수는 소재 시트의 입력값보다 상품 시트의 실제 발송일·시간대별 행을 우선합니다.
    if products is not None and not products.empty:
        product_work = products.copy()
        product_work["_send_run_key"] = _send_run_key_series(product_work)
        product_counts = product_work.groupby("_send_run_key", dropna=False).size()
        period_run_counts = (
            d[["_aggregate_key", "_send_run_key"]]
            .drop_duplicates()
            .assign(_actual_product_count=lambda frame: frame["_send_run_key"].map(product_counts))
        )
        actual_by_period = (
            period_run_counts.dropna(subset=["_actual_product_count"])
            .groupby("_aggregate_key", as_index=False)["_actual_product_count"]
            .sum()
            .rename(columns={"_actual_product_count": "_actual_product_total"})
        )
        run_counts = run_counts.merge(actual_by_period, on="_aggregate_key", how="left")
        run_counts["상품수"] = run_counts["_actual_product_total"].fillna(run_counts["상품수"])
        run_counts = run_counts.drop(columns=["_actual_product_total"])

    g = d.groupby("_aggregate_key", as_index=False).agg(
        _label=("_label", "first"),
        연도=("_sort1", "max"),
        _sort1=("_sort1", "max"),
        _sort2=("_sort2", "max"),
        발송횟수=("_send_run_key", "nunique"),
        발송건수=(send_col, "sum"),
        클릭수=(click_col, "sum"),
        주문건수=("주문건수", "sum"),
        주문수량=("주문수량", "sum"),
        주문금액=("주문금액", "sum"),
    ).merge(run_counts, on="_aggregate_key", how="left").sort_values(["_sort1", "_sort2"])

    if mode == "Monthly":
        g["월"] = g["_label"].str[-2:].astype(int)
    elif mode == "Daily":
        month_map = d.groupby("_label")["_month"].max()
        g["월"] = g["_label"].map(month_map).astype(int)

    g["반응율(Uniq CTR)"] = safe_div(g["클릭수"], g["발송건수"])
    g["객단가"] = safe_div(g["주문금액"], g["주문건수"])
    g["클릭 CVR"] = safe_div(g["주문건수"], g["클릭수"])
    g["발송 CVR"] = safe_div(g["주문건수"], g["발송건수"])
    g["클릭당매출(RPC)"] = safe_div(g["주문금액"], g["클릭수"])
    g["발송대비매출(SPM)"] = safe_div(g["주문금액"], g["발송건수"])
    g["발송당매출(발송횟수)"] = safe_div(g["주문금액"], g["발송횟수"])

    return g.fillna(0).reset_index(drop=True)


def change_label(value, pp: bool = False) -> str:
    if pd.isna(value):
        return "-"
    arrow = "▲" if value > 0 else ("▼" if value < 0 else "-")
    if pp:
        return f"{arrow}{abs(value)*100:.1f}%p"
    return f"{arrow}{abs(value)*100:.1f}%"


def filter_monthly_period(df: pd.DataFrame, option: str, start_key: str | None, end_key: str | None):
    if df.empty or option == "전체":
        return df
    if option.startswith("최근"):
        count = int(re.search(r"\d+", option).group())
        return df.tail(count)
    if option == "직접 선택" and start_key and end_key:
        labels = df["_label"].astype(str)
        return df[(labels >= start_key) & (labels <= end_key)]
    return df


def filter_weekly_period(df: pd.DataFrame, start_week: str, end_week: str):
    if df.empty:
        return df
    labels = df["_label"].astype(str).tolist()
    if start_week not in labels or end_week not in labels:
        return df
    start_idx, end_idx = labels.index(start_week), labels.index(end_week)
    lo, hi = sorted([start_idx, end_idx])
    return df.iloc[lo : hi + 1]


def trend_chart(
    df: pd.DataFrame,
    title: str,
    color: str,
    metric: str = "SPM",
) -> go.Figure:
    """홈 월별·주간·일별: 간결한 선 그래프 + 데이터 포인트 수치 라벨."""
    labels = df["_label"].astype(str).tolist()
    is_ctr = str(metric).upper() == "CTR"
    if is_ctr:
        vals = (df["반응율(Uniq CTR)"].astype(float) * 100).tolist()
        series_name = "CTR (Uniq)"
        yaxis_title = "CTR (%)"
        hover_suffix = "%"
    else:
        vals = df["발송대비매출(SPM)"].astype(float).tolist()
        series_name = "SPM"
        yaxis_title = "SPM"
        hover_suffix = ""

    count = len(labels)
    rgb = tuple(int(color.lstrip("#")[i:i+2], 16) for i in (0, 2, 4))
    fig = go.Figure()

    # 짧은 월별 추이는 전부 표시하고, 긴 주·일별 추이는 그래프 폭에 맞게
    # 약 10~12개 라벨만 표시합니다. 나머지 전체 값은 기존 hover로 확인할 수 있습니다.
    max_visible_labels = 12
    label_step = max(1, math.ceil(count / max_visible_labels))
    labeled_indices = set(range(0, count, label_step))
    if count:
        labeled_indices.add(count - 1)  # 최신 실적은 항상 표시
        # 마지막 두 라벨이 너무 가까우면 최신 값만 남깁니다.
        last_gap = (count - 1) % label_step
        if label_step > 1 and 0 < last_gap <= math.ceil(label_step / 2):
            labeled_indices.discard(((count - 1) // label_step) * label_step)

    value_labels = [
        (f"{value:,.1f}%" if is_ctr else f"{value:,.1f}") if i in labeled_indices else ""
        for i, value in enumerate(vals)
    ]
    line_kwargs = dict(
        x=labels, y=vals,
        line=dict(color=color, width=2.4),
        marker=dict(size=6, color=color),
        fill="tozeroy",
        fillcolor=f"rgba({rgb[0]},{rgb[1]},{rgb[2]},0.09)",
        name=series_name,
        customdata=labels,
        hovertemplate=f"%{{customdata}}<br>{series_name}: %{{y:,.1f}}{hover_suffix}<extra></extra>",
        connectgaps=False,
    )
    if count <= 45:
        # 월별·짧은 기간: 각 점 위에 직접 숫자를 얹습니다.
        fig.add_trace(go.Scatter(
            mode="lines+markers+text",
            text=value_labels,
            textposition="top center",
            textfont=dict(size=10, color="#263244"),
            cliponaxis=False,
            **line_kwargs,
        ))
    else:
        # 일별 전체 기간: 선은 단정하게 유지하고 대표 지점만 숫자·마커로 표기합니다.
        fig.add_trace(go.Scatter(mode="lines", **line_kwargs))
        visible = sorted(labeled_indices)
        fig.add_trace(go.Scatter(
            x=[labels[i] for i in visible],
            y=[vals[i] for i in visible],
            mode="markers+text",
            marker=dict(size=6, color=color),
            text=[value_labels[i] for i in visible],
            textposition="top center",
            textfont=dict(size=10, color="#263244"),
            cliponaxis=False,
            hoverinfo="skip",
            showlegend=False,
        ))

    chart_max = max(vals, default=0)
    # 그래프 위 숫자가 표시된 모든 지점에 X축 주차·날짜도 함께 표시합니다.
    # 숫자 라벨과 하단 축 라벨이 서로 다른 간격으로 생략되지 않도록 같은 인덱스를 사용합니다.
    visible_ticks = [labels[i] for i in sorted(labeled_indices)]
    xaxis_settings = dict(
        type="category", showgrid=False,
        tickmode="array", tickvals=visible_ticks, ticktext=visible_ticks,
        tickangle=-45 if count > 9 else (-30 if count > 6 else 0),
        automargin=True,
        tickfont=dict(size=9 if count > 9 else 10),
    )
    fig.update_layout(
        title=dict(text=title, x=0.5, xanchor="center", y=0.96,
                   font=dict(size=15, color="#263244")),
        height=280,
        margin=dict(l=40, r=28, t=49, b=42),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        hovermode="x",
        showlegend=False,
        xaxis=xaxis_settings,
        yaxis=dict(
            title=dict(text=yaxis_title, font=dict(size=10)),
            tickfont=dict(size=10),
            tickformat=",.1f",
            ticksuffix="%" if is_ctr else "",
            gridcolor="#edf0f5",
            zeroline=False,
            range=[0, max(chart_max * 1.27, 1 if is_ctr else 10)],
        ),
    )
    return fig


def delta_for_latest(df: pd.DataFrame, metric: str, pp: bool = False) -> str:
    if len(df) < 2:
        return "-"
    cur, prev = df.iloc[-1][metric], df.iloc[-2][metric]
    if pp:
        return change_label(cur - prev, pp=True)
    if prev == 0:
        return "-"
    return change_label((cur - prev) / abs(prev))



def product_history_rows(row: pd.Series, history: pd.DataFrame) -> pd.DataFrame:
    """현재 행보다 이전의 동일 상품 이력을 찾습니다. 코드 변경 이슈가 있으면 기존 코드 이력도 연결합니다."""
    prior = history[history["_date"] < row["_date"]].copy()
    masks = []

    for key in ["쇼라코드", "알파코드"]:
        current = clean_identifier_value(row.get(key, ""))
        if current and key in prior.columns:
            masks.append(prior[key].map(clean_identifier_value).eq(current))

    issue = get_sheet_operation_issue(row)
    old_pairs = [
        ("쇼라코드", clean_identifier_value(issue.get("기존쇼라코드",""))),
        ("알파코드", clean_identifier_value(issue.get("기존알파코드",""))),
    ]
    for key, value in old_pairs:
        if value and key in prior.columns:
            masks.append(prior[key].map(clean_identifier_value).eq(value))

    if masks:
        combined = masks[0].copy()
        for m in masks[1:]:
            combined = combined | m
        candidates = prior[combined]
        if not candidates.empty:
            return candidates.sort_values("_date")

    name = str(row.get("상품명", "")).strip()
    if name and "상품명" in prior.columns:
        return prior[prior["상품명"].astype(str).str.strip().eq(name)].sort_values("_date")
    return prior.iloc[0:0].copy()


def target_label(row: pd.Series, include_seg: bool = True) -> str:
    values = []
    for col in ["성별", "연령"]:
        value = clean_identifier_value(row.get(col, ""))
        if value:
            values.append(value)
    if include_seg:
        seg = clean_identifier_value(row.get("SEG", ""))
        if seg:
            values.append(f"SEG{seg}")
    return " ".join(values).strip()


def base_target_label(row: pd.Series) -> str:
    """SEG를 제외한 성별·연령 기준 타겟 라벨."""
    return target_label(row, include_seg=False)


def product_history_summary(row: pd.Series, history: pd.DataFrame) -> dict:
    prior = product_history_rows(row, history)
    if prior.empty:
        return {
            "운영횟수": 0,
            "평균매출": 0,
            "최고매출": 0,
            "최고타겟": "",
            "최근이력": None,
            "동일타겟이력": pd.DataFrame(),
            "과거이력": prior,
        }

    prior = prior.copy()
    prior["_target"] = prior.apply(target_label, axis=1)
    target_stats = (
        prior.groupby("_target", dropna=False)["주문금액"]
        .agg(["mean", "max", "count"])
        .sort_values(["mean", "max", "count"], ascending=False)
    )
    best_target = ""
    if not target_stats.empty:
        best_target = str(target_stats.index[0]).strip()

    current_target = target_label(row)
    same_target = prior[prior["_target"].eq(current_target)].copy()

    return {
        "운영횟수": int(len(prior)),
        "평균매출": float(prior["주문금액"].mean()),
        "최고매출": float(prior["주문금액"].max()),
        "최고타겟": best_target,
        "최근이력": prior.iloc[-1],
        "동일타겟이력": same_target,
        "과거이력": prior,
    }


def product_history_including_current(row: pd.Series, history: pd.DataFrame) -> pd.DataFrame:
    """현재 발송 건을 포함해 동일 상품의 누적 이력을 찾습니다."""
    cumulative = history[history["_date"] <= row["_date"]].copy()

    for key in ["쇼라코드", "알파코드"]:
        current = clean_identifier_value(row.get(key, ""))
        if current and key in cumulative.columns:
            candidates = cumulative[cumulative[key].map(clean_identifier_value).eq(current)]
            if not candidates.empty:
                return candidates.sort_values(["_date", "주문금액"])

    name = str(row.get("상품명", "")).strip()
    if name and "상품명" in cumulative.columns:
        return cumulative[
            cumulative["상품명"].astype(str).str.strip().eq(name)
        ].sort_values(["_date", "주문금액"])

    return cumulative.iloc[0:0].copy()


def add_history_columns(current_df: pd.DataFrame, history: pd.DataFrame) -> pd.DataFrame:
    """일일 상품표용 최고 실적 정보는 현재 발송일을 포함해 계산합니다."""
    out = current_df.copy()

    highest_amounts = []
    highest_dates = []
    highest_targets = []

    for _, row in out.iterrows():
        cumulative = product_history_including_current(row, history)

        if cumulative.empty:
            highest_amounts.append(float(row.get("주문금액", 0)))
            highest_dates.append(row.get("_date"))
            highest_targets.append(target_label(row))
            continue

        max_amount = float(cumulative["주문금액"].max())
        # 동일 최고매출이 여러 건이면 가장 최근 발송 건을 사용
        best_rows = cumulative[cumulative["주문금액"].eq(max_amount)].sort_values("_date")
        best_row = best_rows.iloc[-1]

        highest_amounts.append(max_amount)
        highest_dates.append(best_row.get("_date"))
        highest_targets.append(target_label(best_row))

    out["최고매출"] = highest_amounts
    out["최고일자"] = [
        pd.to_datetime(value).strftime("%Y-%m-%d")
        if pd.notna(pd.to_datetime(value, errors="coerce"))
        else ""
        for value in highest_dates
    ]
    out["최고타겟"] = highest_targets
    return out


def promotion_label(row: pd.Series) -> str:
    """프로모션 관련 컬럼의 실제 운영값만 표시합니다."""
    non_promo = {"", "-", "0", "x", "n", "no", "미진행", "일반", "일반기간", "해당없음", "없음", "nan", "none"}
    for col in ["프로모션명", "프로모션", "보답프로그램", "행사명", "기획전명"]:
        value = str(row.get(col, "")).strip()
        if value.lower() not in non_promo:
            return value
    return "-"


def is_promotional(row: pd.Series) -> bool:
    return promotion_label(row) != "-"


def coefficient_of_variation(values: pd.Series) -> float:
    values = pd.to_numeric(values, errors="coerce").dropna()
    if len(values) < 2 or values.mean() == 0:
        return 0.0
    return float(values.std(ddof=0) / abs(values.mean()))


def linear_trend_rate(values: pd.Series) -> float:
    """운영 순서 기준 단순 추세 기울기를 평균 대비 비율로 반환합니다."""
    vals = pd.to_numeric(values, errors="coerce").dropna().astype(float)
    if len(vals) < 3 or vals.mean() == 0:
        return 0.0
    x = pd.Series(range(len(vals)), dtype=float)
    x_mean, y_mean = x.mean(), vals.mean()
    denom = float(((x - x_mean) ** 2).sum())
    if denom == 0:
        return 0.0
    slope = float(((x - x_mean) * (vals.reset_index(drop=True) - y_mean)).sum() / denom)
    return slope / abs(y_mean)


def insight_confidence(sample_size: int) -> str:
    if sample_size >= 5:
        return "높음"
    if sample_size >= 3:
        return "보통"
    return "참고"


def make_product_history_table(row: pd.Series, history: pd.DataFrame, limit: int = 10) -> pd.DataFrame:
    """현재 건을 포함한 동일 상품 최근 발송 이력을 화면 표시용으로 생성합니다."""
    hist = product_history_including_current(row, history).copy()
    if hist.empty:
        return pd.DataFrame()
    hist = hist.sort_values("_date", ascending=False).head(limit).copy()
    hist["발송일"] = hist["_date"].dt.strftime("%Y-%m-%d")
    hist["타겟"] = hist.apply(target_label, axis=1)
    hist["프로모션"] = hist.apply(promotion_label, axis=1)
    if "발송일 최저가" in hist.columns:
        hist["발송일 최저가 여부"] = hist.apply(
            lambda r: (
                "O" if float(r.get("발송일 최저가", 0) or 0) > 0
                and float(r.get("멤버십혜택가", 0) or 0) <= float(r.get("발송일 최저가", 0) or 0)
                else ("X" if float(r.get("발송일 최저가", 0) or 0) > 0 else "-")
            ), axis=1,
        )
    else:
        hist["발송일 최저가 여부"] = "-"
    cols = ["발송일", "타겟", "주문금액"]
    if "멤버십혜택가" in hist.columns:
        cols.append("멤버십혜택가")
    cols += ["발송일 최저가 여부", "프로모션"]
    view = hist[[c for c in cols if c in hist.columns]].copy()
    for col in ["주문금액", "멤버십혜택가"]:
        if col in view.columns:
            view[col] = view[col].map(format_integer_price)
    return view.reset_index(drop=True)


def _daily_marketing_season_context(product_name: str, current_date) -> dict:
    """상품명 + 운영월 기준 일일실적용 시즌/마케팅 캘린더 맥락."""
    name = str(product_name or "").lower()
    dt = pd.to_datetime(current_date, errors="coerce")
    month = int(dt.month) if pd.notna(dt) else 0
    rules = [
        ({6,7,8}, ["냉감","쿨링","듀라론","인견","아이스","쿨매트","냉감패드","냉감이불","베개커버"],
         "폭염·열대야 수요가 집중되는 여름 냉감 침구 시즌", "냉감 소재·세탁 편의성·통기성·간편 교체 등 체감 기능이 명확한 상품"),
        ({5,6,7,8}, ["선풍기","써큘","서큘","에어컨","냉풍기"],
         "기온 상승과 폭염 대비 수요가 확대되는 여름 냉방가전 시즌", "저소음·리모컨·공기순환·공간효율 등 사용 편의성이 강화된 상품"),
        ({6,7,8}, ["우산","우양산","양산"], "장마와 폭염 수요가 동시에 발생하는 여름 시즌", "경량·암막·휴대성·자동 기능 등 계절 사용성이 명확한 상품"),
        ({6,7,8}, ["선크림","선케어","자외선","썬크림"], "자외선 노출과 야외활동이 증가하는 여름 선케어 시즌", "휴대성·사용감·자외선 차단 기능이 명확한 상품"),
        ({7,8,9}, ["갈치","생선","수산","전복"], "휴가철·보양식·가정식 수요가 함께 움직이는 여름 식품 시즌", "손질 편의성·중량·구성 혜택이 명확한 상품"),
        ({9,10,11}, ["홍삼","영양제","유산균"], "환절기 건강관리와 명절 선물 수요가 확대되는 가을 시즌", "복용 편의성·구성 혜택·선물 적합성이 명확한 상품"),
        ({11,12,1,2}, ["온열","전기요","히터","난방","기모"], "기온 하락으로 보온·난방 수요가 집중되는 겨울 시즌", "보온성·안전성·전력 효율·사용 편의성이 명확한 상품"),
    ]
    for months, keywords, context, attributes in rules:
        if month in months and any(k in name for k in keywords):
            return {"context": context, "attributes": attributes}
    return {}


def _daily_price_competitiveness(current_price: float, lowest: float) -> dict:
    """최저가 대비 차이를 차이율로 판정."""
    if current_price <= 0 or lowest <= 0:
        return {}
    advantage = (lowest-current_price)/lowest
    if advantage >= .05: return {"level":"strong","rate":advantage}
    if advantage >= .01: return {"level":"moderate","rate":advantage}
    if advantage >= -.01: return {"level":"same","rate":advantage}
    return {"level":"weak","rate":advantage}


def _v4464_num(v, default=0.0):
    try:
        if v is None:
            return default
        x = float(v)
        if pd.isna(x):
            return default
        return x
    except Exception:
        return default


def _v4464_report_tone(text):
    """일일 상품 인사이트를 '데이터 → 해석 → 운영 시사점' 형식으로 통일합니다."""
    if text is None:
        return text

    s = str(text).strip()
    if not s:
        return s

    phrase_rules = [
        ("동일 조건의 성과 개선으로 단정하기에는 한계가 있습니다", "동일 조건의 성과 개선 판단 제한"),
        ("직접적인 성과 비교에는 한계가 있습니다", "직접적인 성과 비교 제한"),
        ("타겟별 반응 차이를 고려한 해석이 필요합니다", "타겟별 반응 차이 고려 필요"),
        ("타겟별 반응 차이를 함께 확인할 필요가 있습니다", "타겟별 반응 차이 추가 확인 필요"),
        ("역대 최고 실적을 경신했습니다", "역대 최고 실적 경신"),
        ("재TEST가 필요합니다", "재TEST 필요"),
        ("교체 편성이 필요합니다", "교체 편성 필요"),
        ("가격 차별화가 제한적입니다", "가격 차별화 제한"),
        ("검토하는 것이 좋습니다", "검토 권장"),
        ("검토하는 것이 필요합니다", "검토 필요"),
        ("검토하는 것이 적절합니다", "검토 적절"),
        ("확인하는 것이 필요합니다", "확인 필요"),
        ("확인할 필요가 있습니다", "확인 필요"),
        ("병행할 수 있습니다", "병행 가능"),
        ("재편성을 진행하지 않는 것이 적절합니다", "재편성 제외"),
        ("진행하지 않는 것이 적절합니다", "진행 제외"),
        ("가능성이 있습니다", "가능성 존재"),
        ("영향이 있을 수 있습니다", "영향 가능성 존재"),
        ("것으로 보입니다", "것으로 판단"),
        ("확보했음에도", "확보 → 다만"),
        ("기록했음에도", "기록 → 다만"),
        ("확인했으나", "확인 → 다만"),
        ("기록했으나", "기록 → 다만"),
        ("증가했으나", "증가 확인 → 다만"),
        ("감소했으나", "감소 확인 → 다만"),
        ("그쳤습니다", "기록"),
        ("그쳐", "기록으로"),
    ]
    for before, after in phrase_rules:
        s = s.replace(before, after)

    ending_rules = [
        (r"확인되었습니다$", "확인"),
        (r"확인됩니다$", "확인"),
        (r"확인했습니다$", "확인"),
        (r"기록되었습니다$", "기록"),
        (r"기록했습니다$", "기록"),
        (r"유지되었습니다$", "유지"),
        (r"유지했습니다$", "유지"),
        (r"확보되었습니다$", "확보"),
        (r"확보했습니다$", "확보"),
        (r"개선되었습니다$", "개선 확인"),
        (r"개선됐습니다$", "개선 확인"),
        (r"감소했습니다$", "감소 확인"),
        (r"증가했습니다$", "증가 확인"),
        (r"낮았습니다$", "낮은 수준 확인"),
        (r"높았습니다$", "높은 수준 확인"),
        (r"저조했습니다$", "저조"),
        (r"제한적이었습니다$", "제한"),
        (r"제한적입니다$", "제한"),
        (r"필요합니다$", "필요"),
        (r"필요했습니다$", "필요"),
        (r"적절합니다$", "적절"),
        (r"가능합니다$", "가능"),
        (r"어렵습니다$", "어려움"),
        (r"보입니다$", "판단"),
        (r"판단됩니다$", "판단"),
        (r"예상됩니다$", "예상"),
        (r"권장합니다$", "권장"),
        (r"좋습니다$", "권장"),
        (r"바랍니다$", "권장"),
        (r"있습니다$", "존재"),
        (r"없습니다$", "없음"),
        (r"입니다$", ""),
        (r"합니다$", ""),
    ]

    s = s.replace(">", "→")
    s = re.sub(r"(?<!\d)[.!?]+(?=\s|$)", " → ", s)
    s = re.sub(r"\s*→\s*", " → ", s)

    segments = [seg.strip(" ,") for seg in s.split("→") if seg.strip(" ,")]
    normalized = []

    for seg in segments:
        seg = re.sub(r"\s+", " ", seg).strip()
        for pattern, replacement in ending_rules:
            updated = re.sub(pattern, replacement, seg)
            if updated != seg:
                seg = updated.strip()
                break

        seg = re.sub(r"(?<!\d)\.(?!\d)", "", seg)
        seg = re.sub(r"\s+", " ", seg).strip(" ,")
        if seg:
            normalized.append(seg)

    deduped = []
    for seg in normalized:
        if not deduped or deduped[-1] != seg:
            deduped.append(seg)

    return " → ".join(deduped)


def _v4464_daily_action(*, order_amount, is_first_run=False,
                        benefit_price=None, compare_lowest=None,
                        historical_avg=None, run_count=0,
                        issue_text=None, product_type=""):
    """상품구분과 주문금액을 기준으로 일일실적의 최종 운영 제안을 결정합니다."""
    amount = _v4464_num(order_amount)
    avg = _v4464_num(historical_avg)
    runs = int(_v4464_num(run_count))
    ptype = str(product_type or "").replace(" ", "")
    is_similar_new = "유사신규" in ptype
    is_new = ("신규" in ptype and not is_similar_new) or (not ptype and is_first_run)
    is_replanned = "재편성" in ptype or (not is_new and not is_similar_new)

    issue_s = str(issue_text or "")
    if any(k in issue_s for k in ["판매중단", "판매 중단", "재고부족", "재고 부족",
                                  "품절", "가격오류", "가격 오류", "링크오류", "노출오류"]):
        return ("운영 이슈 영향이 포함된 회차로 상품 자체 성과 판단 보류 → "
                "정상 판매 조건 확보 후 동일 조건 재검증 필요")

    # 신규: 최초 TEST 후 성과 구간별 운영 정책
    if is_new and is_first_run:
        if amount < 1_000_000:
            return "신규 첫 TEST 100만원 미만으로 추가 재편성 제외"
        if amount < 2_000_000:
            return "신규 관찰상품으로 조건 1개 조정 후 1회 재시도, 최대 2회 내 200만원 이상 회복 여부 확인"
        if amount < 3_000_000:
            return "신규 안정상품으로 재편성 검토, 총 2~3회 이내 성과 재현성 확인"
        if amount < 5_000_000:
            return "신규 우수상품 등록 후 동일 타겟 재검증 및 미발송 SEG 확대 검토"
        return "신규 핵심 운영상품 등록 후 우선 재편성 및 타겟·SEG 확대 검토"

    # 유사신규: 유사도별 기본 운영 범위를 적용하되 성과가 명확하면 등급 정책 우선
    if is_similar_new and is_first_run:
        if amount < 1_000_000:
            return "유사신규 첫 TEST 100만원 미만으로 추가 재편성 제외"
        if amount < 2_000_000:
            return "유사신규 관찰상품으로 유사도·가격·타겟 조건 조정 후 1회 재시도 검토"
        if amount < 3_000_000:
            return "유사신규 안정상품으로 중간 유사도 기준 1~3회 확대 TEST 검토"
        if amount < 5_000_000:
            return "유사신규 우수상품으로 기존 우수상품 기준 3~5회 운영 가능성 검토"
        return "유사신규 핵심 운영상품으로 기존 우수상품 수준의 우선 편성 및 확장 검토"

    # 신규·유사신규라도 과거 운영 이력이 있으면 첫 TEST가 아닌 누적 운영 기준 적용
    if (is_new or is_similar_new) and not is_first_run:
        if amount < 1_000_000:
            if runs >= 1:
                return "최근 2회 이상 100만원 미만으로 추가 재편성 우선순위 하향 → 동일 카테고리 내 검증 상품으로 교체 검토"
            return "100만원 미만으로 추가 재편성 우선순위 하향"
        if amount < 2_000_000:
            return "최근 운영 이력을 반영해 조건 조정 후 1회 재검증 검토"
        if amount < 3_000_000:
            return "누적 운영 기준 안정상품으로 성과 재현성 추가 확인"
        if amount < 5_000_000:
            return "누적 운영 기준 우수상품으로 동일 타겟 재검증 및 미발송 SEG 확대 검토"
        return "누적 운영 기준 핵심상품으로 우선 재편성 및 타겟·SEG 확대 검토"

    # 재편성: 누적 운영 상품의 절대 성과 기준
    if is_replanned:
        if amount < 1_000_000:
            if runs >= 2 and avg > 0 and amount <= avg * 0.7:
                return "재편성 100만원 미만 및 과거 평균 대비 부진으로 동일 조건 추가 편성 제외"
            return "재편성 100만원 미만으로 원칙적 추가 편성 제외"
        if amount < 2_000_000:
            return "재편성 관찰상품으로 가격·타겟 개선 가능 시에만 필요 편성 검토"
        if amount < 3_000_000:
            return "재편성 안정상품으로 운영 유지, 가격·타겟별 성과 비교 후 우선순위 판단"
        if amount < 5_000_000:
            return "재편성 우수상품으로 동일 조건 재현성 확인 후 운영 비중 확대 검토"
        return "재편성 핵심 운영상품으로 우선 편성 유지 및 미발송 SEG 확대 검토"

    return "가격·타겟·상품 적합도 조건 재점검 후 선택적 재TEST"

def _v4464_weekly_category_line(text):
    """Weekly style change ONLY for product/category insight lines."""
    s = "" if text is None else str(text)
    if not any(tok in s for tok in ("상품별 편차", "카테고리보다 검증 상품 중심 편성")):
        return text
    return _v4464_report_tone(s)



def _build_new_product_grade_insight(amount, is_new=False, is_similar_new=False):
    """신규·유사신규 첫 TEST 성과를 운영 정책과 동일한 5단계 기준으로 해석합니다."""
    if not (is_new or is_similar_new):
        return ""
    label = "신규" if is_new else "유사신규"
    amt = compact_money(amount)
    if amount < 1_000_000:
        return f"{label} 첫 TEST에서 {amt} 기록 > 초기 구매 반응 제한, 운영 기준상 추가 재편성 제외"
    if amount < 2_000_000:
        return f"{label} 첫 TEST에서 {amt} 기록 > 관찰상품 수준, 조건 조정 후 1회 재시도 검토"
    if amount < 3_000_000:
        return f"{label} 첫 TEST에서 {amt} 기록 > 안정상품 수준, 2~3회 이내 성과 재현성 검토"
    if amount < 5_000_000:
        return f"{label} 첫 TEST에서 {amt} 기록 > 우수상품 수준, 우수상품 등록 및 타겟 확장 검토"
    return f"{label} 첫 TEST에서 {amt} 기록 > 핵심상품 수준, 핵심 운영상품 등록 및 우선 재편성 검토"


def _v4481_match_season_context(row: pd.Series, month: int | None = None) -> dict:
    """시즌 인사이트 false positive/negative 방지용 교차판정.
    - 월/시즌 시점
    - 핵심 상품군 alias
    - 보조 속성
    - 카테고리
    를 함께 사용하며, 단일 범용 키워드만으로는 매칭하지 않음.
    """
    name = str(row.get("상품명", "") or "").lower().replace(" ", "")
    category = str(
        row.get("카테고리",
            row.get("대분류",
                row.get("중분류", "")
            )
        ) or ""
    ).lower().replace(" ", "")
    if month is None:
        dt = pd.to_datetime(row.get("_date", row.get("발송일", None)), errors="coerce")
        month = int(dt.month) if pd.notna(dt) else None

    rules = [
        {
            "key": "여름냉방가전",
            "months": {6, 7, 8},
            "product_any": [
                "선풍기","손풍기","핸디팬","미니팬","써큘레이터","서큘레이터",
                "에어써큘레이터","냉풍기","에어컨"
            ],
            "support_any": ["냉각","에어쿨","쿨링","bldc","휴대용","스탠드","탁상용"],
            "category_any": ["가전","디지털"],
            "exclude_any": ["샴푸","치약","화장품","침구","이불","패드","매트","티셔츠","의류","음료"],
            "context": "폭염·휴가철 휴대용 냉방가전 수요가 확대되는 여름 시즌",
        },
        {
            "key": "여름냉감침구",
            "months": {6, 7, 8},
            "product_any": ["침구","이불","패드","매트","토퍼"],
            "support_any": ["냉감","쿨링","시원","여름"],
            "category_any": ["침구","생활"],
            "exclude_any": ["샴푸","치약","화장품","선풍기","손풍기","써큘레이터","서큘레이터","티셔츠","음료"],
            "context": "폭염·열대야 수요가 집중되는 여름 냉감 침구 시즌",
        },
        {
            "key": "여름보양식",
            "months": {6, 7, 8},
            "product_any": ["삼계탕","갈치","장어","추어탕","보양","국밥","탕","전복"],
            "support_any": ["여수","순살","간편식","가정식","보양식"],
            "category_any": ["식품","건강"],
            "exclude_any": ["샴푸","화장품","가전","선풍기","침구"],
            "context": "여름 휴가철·보양식 수요가 형성되는 시즌",
        },
    ]

    for rule in rules:
        if month not in rule["months"]:
            continue
        if any(tok in name for tok in rule["exclude_any"]):
            continue

        product_match = any(tok in name for tok in rule["product_any"])
        support_match = any(tok in name for tok in rule["support_any"])
        category_match = any(tok in category for tok in rule["category_any"])

        # 핵심 상품군 일치는 필수. 범용 키워드(쿨링 등) 단독 매칭 금지.
        if not product_match:
            continue

        score = 2
        if support_match:
            score += 1
        if category_match:
            score += 2

        # 핵심 상품군 + (보조속성 또는 카테고리) 이상일 때만 시즌 인정
        if score >= 3:
            return {
                "matched": True,
                "key": rule["key"],
                "context": rule["context"],
                "score": score,
                "product_match": product_match,
                "support_match": support_match,
                "category_match": category_match,
            }

    return {"matched": False, "key": "", "context": "", "score": 0}

def _v4482_time_key(v):
    """일일실적 발송시간 join/display 공통 정규화: time/datetime/string/Excel fraction 지원."""
    import datetime as _dt
    if v is None:
        return ""
    try:
        if pd.isna(v):
            return ""
    except Exception:
        pass
    if isinstance(v, _dt.time):
        return v.strftime("%H:%M")
    if isinstance(v, (_dt.datetime, pd.Timestamp)):
        return v.strftime("%H:%M")
    if isinstance(v, (int, float)):
        x=float(v)
        if 0 <= x < 1:
            mins=int(round(x*1440)) % 1440
            return f"{mins//60:02d}:{mins%60:02d}"
        if x.is_integer():
            compact = str(int(x)).zfill(4)
            hour, minute = int(compact[:-2]), int(compact[-2:])
            if 0 <= hour <= 23 and 0 <= minute <= 59:
                return f"{hour:02d}:{minute:02d}"
    s=str(v).strip()
    if s.lower() in {"", "nan", "nat", "none"}:
        return ""
    # 10:00 / 10시 / 10시 30분 형식
    m=re.search(r"(?<!\d)(\d{1,2})\s*(?::|시)\s*(\d{1,2})?", s)
    if m:
        hour = int(m.group(1))
        minute = int(m.group(2) or 0)
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            return f"{hour:02d}:{minute:02d}"
    # 1000 / 1200 / 1600 및 숫자로 저장된 Excel 시간값
    compact_match = re.fullmatch(r"(\d{3,4})(?:\.0+)?", s)
    if compact_match:
        compact = compact_match.group(1).zfill(4)
        hour, minute = int(compact[:-2]), int(compact[-2:])
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            return f"{hour:02d}:{minute:02d}"
    try:
        numeric_value = float(s)
        if 0 <= numeric_value < 1:
            mins = int(round(numeric_value * 1440)) % 1440
            return f"{mins//60:02d}:{mins%60:02d}"
    except (TypeError, ValueError):
        pass
    try:
        z=pd.to_datetime(s, errors="coerce")
        return z.strftime("%H:%M") if pd.notna(z) else ""
    except Exception:
        return ""


def _daily_row_time(row) -> str:
    """각 시트의 실제 시간대 열만 공통 HH:MM 값으로 반환합니다."""
    return _v4482_time_key(row.get("시간대", ""))


def _daily_time_minutes(value) -> int:
    """정렬 가능한 분 단위 시간값. 미확인 시간은 하루 끝으로 보냅니다."""
    time_key = _v4482_time_key(value)
    if not time_key:
        return 24 * 60
    hour, minute = time_key.split(":", 1)
    return int(hour) * 60 + int(minute)

def _v4489_target_aware_recovery(cumulative: pd.DataFrame) -> dict:
    """타겟 변경으로 발생한 일시적 저성과와 다음 회차 회복을 구분합니다."""
    if cumulative is None or len(cumulative) < 3:
        return {}
    recent = cumulative.sort_values("_date").tail(5).copy()
    recent["_base_target"] = recent.apply(base_target_label, axis=1)
    last3 = recent.tail(3).reset_index(drop=True)
    a, b, c = [float(v or 0) for v in last3["주문금액"].tolist()]
    ta, tb, tc = last3["_base_target"].astype(str).tolist()
    if ta and tc and ta == tc and tb != tc and b < min(a, c) * 0.5 and c >= 2_000_000:
        baseline = recent[recent["_base_target"].eq(tc)]["주문금액"]
        typical = float(baseline.median()) if not baseline.empty else c
        typical_million = max(1, int(round(typical / 1_000_000))) * 100
        dip_date = pd.to_datetime(last3.iloc[1]["_date"], errors="coerce")
        date_text = f"{dip_date.month}/{dip_date.day}" if pd.notna(dip_date) else "직전 회차"
        sentence = (
            f"최근 운영 실적은 일시적인 변동은 있었으나 전반적으로 {typical_million}만원 내외의 성과를 유지하고 있습니다. "
            f"{date_text} {tb} 타겟에서 성과가 낮았으나 다음날 {tc} 타겟에서 회복되어 "
            "상품 경쟁력 저하보다는 타겟 영향 가능성을 우선 검토하는 것이 적절합니다."
        )
        return {"sentence": sentence, "evidence": "최근 3회 타겟 변경 및 회복 흐름", "recovered": True}
    return {}


def generate_insight_report(row: pd.Series, history: pd.DataFrame, issue: dict | None = None) -> dict:
    """상품별 핵심 인사이트를 생성합니다. 운영 이슈가 있으면 성과 판단보다 우선 반영합니다."""
    name = str(row.get("상품명", "")).strip()
    amount = float(row.get("주문금액", 0) or 0)
    current_target = target_label(row)
    current_date = pd.to_datetime(row.get("_date"), errors="coerce")
    current_price = float(row.get("멤버십혜택가", 0) or 0)
    grade = product_grade(amount)
    season_ctx = _daily_marketing_season_context(name, current_date)
    # V4.4.81: 기존 시즌 판정 결과를 상품군/속성/카테고리 교차검증으로 재검증.
    # 잘못 붙는 시즌(false positive)은 제거하고, 손풍기/핸디팬 등 누락(false negative)은 보완.
    _month_for_season = None
    try:
        _dt_for_season = pd.to_datetime(row.get("_date", row.get("발송일", None)), errors="coerce")
        _month_for_season = int(_dt_for_season.month) if pd.notna(_dt_for_season) else None
    except Exception:
        _month_for_season = None
    _season_guard = _v4481_match_season_context(row, _month_for_season)
    if _season_guard.get("matched"):
        season_ctx = dict(season_ctx or {})
        season_ctx["context"] = _season_guard["context"]
        season_ctx["matched"] = True
        season_ctx["key"] = _season_guard["key"]
    else:
        # 기존 시즌문구가 있더라도 교차검증 실패 시 시즌 인사이트 생성을 막음
        season_ctx = {}

    summary = product_history_summary(row, history)
    prior = summary["과거이력"].copy().sort_values("_date")
    same_target = summary["동일타겟이력"].copy()
    cumulative = product_history_including_current(row, history).copy().sort_values("_date")
    insights: list[tuple[int, str, str, str, str]] = []

    # V4.4.79: 신규/유사신규 판정은 상품구분 값을 우선 사용하고,
    # 값이 없을 때만 과거 동일상품 운영이력 0회를 신규 첫 TEST 보조 기준으로 사용.
    _ptype_raw = str(
        row.get("상품구분",
            row.get("편성구분",
                row.get("운영구분",
                    row.get("신규구분", "")
                )
            )
        ) or ""
    ).strip()
    _ptype_norm = _ptype_raw.replace(" ", "")
    _is_similar_new = "유사신규" in _ptype_norm
    _is_new = ("신규" in _ptype_norm and not _is_similar_new)
    if not _ptype_norm and int(summary.get("운영횟수", 0) or 0) == 0:
        _is_new = True

    _new_product_insight = _build_new_product_grade_insight(
        amount,
        is_new=_is_new,
        is_similar_new=_is_similar_new,
    )
    risks: list[str] = []
    issue = issue or {}
    issue_types = set(issue.get("유형", []))
    critical_issue = bool(issue_types.intersection({"판매중단", "가격오류"}))

    def add(priority: int, category: str, sentence: str, evidence: str = "", confidence: str = "보통"):
        if sentence and sentence not in [item[2] for item in insights]:
            insights.append((priority, category, sentence, evidence, confidence))

    if issue_types:
        issue_text = "·".join(sorted(issue_types))
        detail = issue.get("메모", "")
        if issue.get("source") == "운영이슈 시트" and issue_text == "코드 변경":
            # 화면 최상단의 '이슈: 코드 변경 / (기존)...'에서 명확히 표시하므로
            # 성과 인사이트에는 중복 설명을 추가하지 않음.
            pass
        else:
            sentence = f"금번 운영에서 {issue_text} 이슈가 등록되어 주문금액만으로 정상적인 상품 반응을 판단하기 어렵습니다."
            if detail:
                sentence += f" ({detail})"
            add(120, "운영 이슈", sentence, "운영 이슈 등록", "높음")

    # 신규/유사신규 첫 TEST 인사이트는 일반 등급 문구보다 우선 노출
    if _new_product_insight:
        add(
            99,
            "신규 상품",
            _new_product_insight,
            f"{_ptype_raw or '과거 동일상품 운영이력 0회'} 기준",
            "높음" if _ptype_raw else "참고",
        )

    # 현재 주문금액 등급에 따른 기본 평가
    # 같은 의미라도 상품·타겟 조건별로 표현을 달리해 문장 반복을 줄입니다.
    sentence_key = f"{name}|{current_target}|{grade}|{int(amount)}"
    if not critical_issue:
        if amount < 1_000_000:
            sentence = stable_variant(sentence_key, [
                f"금번 {compact_money(amount)}으로 100만원 미만의 부진 상품 수준을 기록해 기대 대비 매우 저조한 실적입니다.",
                f"금번 주문금액은 {compact_money(amount)}으로, MMS 메인 상품으로 활용하기에는 반응이 제한",
                f"금번 {compact_money(amount)}에 그치며 가격·타겟 조건 대비 구매 반응이 충분히 확보되지 않았습니다.",
                f"금번 주문금액이 {compact_money(amount)}으로 100만원 미만에 머물러 상품 적합도 재검토가 필요",
            ])
            add(97, "금번 성과", sentence, "현재 주문금액 기준", "높음")
        elif amount < 2_000_000:
            sentence = stable_variant(sentence_key, [
                f"금번 {compact_money(amount)}으로 관찰 상품 수준 기록 > 추가 성과 확대 가능성 검증 필요",
                f"금번 주문금액은 {compact_money(amount)}으로 목표 수준 대비 다소 미달",
                f"금번 {compact_money(amount)}을 기록해 기본 수요는 확인했으나 메인 상품 성과로는 다소 제한",
                f"금번 주문금액이 {compact_money(amount)}으로 200만원 미만에 머물러 추가 조건 검증이 필요",
            ])
            add(84 if _new_product_insight else 91, "금번 성과", sentence, "현재 주문금액 기준", "높음")
        elif amount < 3_000_000:
            sentence = stable_variant(sentence_key, [
                f"금번 {compact_money(amount)}으로 안정 상품 수준을 기록해 상품당 목표 250만원에 근접한 성과",
                f"금번 주문금액은 {compact_money(amount)}으로 목표 수준 전후의 안정적인 성과를 확보",
                f"금번 {compact_money(amount)}을 기록해 추가 운영 여부를 판단할 수 있는 기본 성과를 확보",
            ])
            add(75, "금번 성과", sentence, "현재 주문금액 기준", "높음")
        elif amount < 5_000_000:
            sentence = stable_variant(sentence_key, [
                f"금번 {compact_money(amount)}으로 우수 상품 수준의 성과를 확보",
                f"금번 주문금액은 {compact_money(amount)}으로 목표를 상회하는 양호한 판매 성과를 기록.",
                f"금번 {compact_money(amount)}을 기록해 재편성 검토가 가능한 우수 성과를 확인",
            ])
            add(80, "금번 성과", sentence, "현재 주문금액 기준", "높음")
        else:
            sentence = stable_variant(sentence_key, [
                f"금번 {compact_money(amount)}으로 핵심 상품 수준의 매우 우수한 성과를 기록.",
                f"금번 주문금액은 {compact_money(amount)}으로 핵심 매출 견인 상품 수준의 성과를 확보",
                f"금번 {compact_money(amount)}을 기록하며 차주 핵심 편성 후보로 검토할 수 있는 성과를 확인",
            ])
            add(90, "금번 성과", sentence, "현재 주문금액 기준", "높음")

    # 성과 및 추세
    if not prior.empty:
        past_max, past_avg = float(prior["주문금액"].max()), float(prior["주문금액"].mean())
        if amount > past_max and amount >= 3_000_000:
            add(100, "성과", f"금번 {current_target or '운영 타겟'}에서 {compact_money(amount)}을 기록하며 역대 최고 실적 경신", f"과거 최고 {compact_money(past_max)}", insight_confidence(len(prior)))
        elif past_avg > 0 and amount >= past_avg * 1.5 and amount >= 3_000_000:
            add(90, "성과", f"과거 평균 대비 주문금액이 {((amount/past_avg)-1)*100:.0f}% 증가해 거래액 성장 확인", f"과거 평균 {compact_money(past_avg)}", insight_confidence(len(prior)))
        elif past_avg > 0 and amount <= past_avg * 0.7:
            decline_pct = (1 - amount / past_avg) * 100
            decline_sentence = stable_variant(sentence_key + "|decline", [
                f"금번 주문금액이 과거 평균 대비 {decline_pct:.0f}% 낮아 성과 둔화가 확인",
                f"과거 평균 대비 주문금액이 {decline_pct:.0f}% 감소해 최근 판매 흐름이 약화",
                f"금번 실적은 과거 평균의 {amount/past_avg*100:.0f}% 수준으로, 이전 운영 대비 반응이 제한",
                f"과거 평균 대비 {decline_pct:.0f}% 낮은 성과를 기록해 운영 조건 재점검이 필요",
            ])
            add(88, "성과", decline_sentence, f"과거 평균 {compact_money(past_avg)}", insight_confidence(len(prior)))
            risks.append("최근 성과 둔화")

    recent3 = cumulative.tail(3)
    if len(recent3) == 3:
        vals = recent3["주문금액"].astype(float).tolist()
        growth = vals[2] / vals[0] - 1 if vals[0] > 0 else 0
        if vals[0] < vals[1] < vals[2] and growth >= 0.15:
            add(95, "성장 추세", f"최근 3회 주문금액이 {compact_money(vals[0])} → {compact_money(vals[1])} → {compact_money(vals[2])}으로 연속 성장 확인", f"첫 회 대비 {growth*100:.0f}% 증가", "보통")
        elif vals[0] > vals[1] > vals[2] and vals[0] > 0 and vals[2] <= vals[0] * 0.8:
            add(89, "성장 추세", f"최근 3회 주문금액이 연속 감소해 운영 조건 재점검이 필요", f"첫 회 대비 {(1-vals[2]/vals[0])*100:.0f}% 감소", "보통")
            risks.append("최근 3회 연속 하락")
        elif min(vals) >= 3_000_000 and coefficient_of_variation(recent3["주문금액"]) <= 0.25:
            add(82, "운영 안정성", "최근 3회 모두 300만원 이상을 기록하고 실적 편차가 제한적이어서 안정적인 판매 흐름이 확인", f"변동계수 {coefficient_of_variation(recent3['주문금액']):.2f}", "보통")

    if len(cumulative) >= 5:
        recent5 = cumulative.tail(5)
        cv = coefficient_of_variation(recent5["주문금액"])
        if float(recent5["주문금액"].mean()) >= 3_000_000 and cv <= 0.30:
            add(87, "운영 안정성", f"최근 5회 평균 {compact_money(recent5['주문금액'].mean())}을 기록하고 변동성이 낮아 반복 검증된 안정형 상품", f"5회 변동계수 {cv:.2f}", "높음")
        elif cv >= 0.75:
            add(70, "운영 위험", "회차별 주문금액 편차가 커 편성 조건에 따른 성과 변동성이 높은 상품", f"5회 변동계수 {cv:.2f}", "높음")
            risks.append("성과 변동성 높음")

    # 동일 주차 중복 제거 후 편성 횟수
    if "주차" in cumulative.columns and "주차" in row.index:
        week_value = str(row.get("주차", "")).strip()
        week_rows = cumulative[cumulative["주차"].astype(str).eq(week_value)].copy()
        if not week_rows.empty:
            unique_keys = [c for c in ["_date", "시간대", "소재", "성별", "연령", "SEG"] if c in week_rows.columns]
            week_unique = week_rows.drop_duplicates(unique_keys) if unique_keys else week_rows
            if len(week_unique) >= 2 and (week_unique["주문금액"] >= 3_000_000).all():
                add(96, "성과", f"금주 총 {len(week_unique)}회 편성, 모든 운영에서 300만원 이상 주문금액 기록", "주차 내 고유 발송 기준", "높음")

    # 타겟 적합도 및 확장성
    if not prior.empty:
        target_df = prior.assign(
            _target=prior.apply(target_label, axis=1),
            _base_target=prior.apply(base_target_label, axis=1),
        )
        target_stats = target_df.groupby("_target")["주문금액"].agg(["mean", "sum", "count"]).sort_values("mean", ascending=False)
        overall_avg = float(prior["주문금액"].mean())
        current_base_target = base_target_label(row)
        if len(same_target) >= 2 and float(same_target["주문금액"].mean()) >= overall_avg * 1.15:
            add(93, "타겟 적합도", f"{current_target} 과거 평균은 {compact_money(same_target['주문금액'].mean())}으로 전체 평균보다 높아 핵심 타겟 적합도가 확인", f"동일 타겟 {len(same_target)}회", insight_confidence(len(same_target)))
        elif same_target.empty and amount >= 3_000_000:
            same_base_prior = target_df[target_df["_base_target"].eq(current_base_target)] if current_base_target else target_df.iloc[0:0]
            if not same_base_prior.empty:
                seg_value = clean_identifier_value(row.get("SEG", ""))
                seg_text = f"SEG{seg_value}" if seg_value else "신규 SEG"
                add(86, "타겟 확장성", f"{current_base_target} 내 {seg_text} 첫 TEST에서 {compact_money(amount)}을 기록해 추가 SEG 검증 근거 확보", f"동일 성별·연령 과거 운영 {len(same_base_prior)}회 / 해당 SEG 첫 운영", "참고")
            else:
                add(86, "타겟 확장성", f"{current_target} 첫 TEST에서 {compact_money(amount)}을 기록해 신규 타겟 추가 검증 근거 확보", "신규 타겟 1회", "참고")
        if len(target_stats) >= 2 and target_stats["sum"].sum() > 0:
            top = target_stats.iloc[0]
            second = target_stats.iloc[1]
            if top["count"] >= 2 and second["count"] >= 2 and top["mean"] >= second["mean"] * 1.5:
                add(92, "타겟 적합도", f"{target_stats.index[0]} 회당 평균이 {compact_money(top['mean'])}으로 차순위 타겟보다 압도적으로 높아 타겟 확장보다 핵심 타겟 집중 운영이 효율적", f"차순위 평균 {compact_money(second['mean'])}", "높음")
            top_share = float(target_stats.iloc[0]["sum"] / target_stats["sum"].sum())
            if len(prior) >= 3 and int(top["count"]) >= 2 and top_share >= 0.7:
                add(67, "타겟 위험", f"누적 주문금액의 {top_share*100:.0f}%가 {target_stats.index[0]}에 집중되어 타겟 편중 여부를 함께 관리해야 합니다.", f"동일 상품 과거 {len(prior)}회 / 해당 타겟 {int(top['count'])}회", insight_confidence(int(top["count"])))
                risks.append("특정 타겟 편중")

    # 프로모션 의존도: 발송일 기준 실제 프로모션명과 일반기간을 비교
    if "프로모션명" in cumulative.columns and len(cumulative) >= 4:
        promo_mask = cumulative["프로모션명"].fillna("-").astype(str).ne("-")
        promo_rows, normal_rows = cumulative[promo_mask], cumulative[~promo_mask]
        if len(promo_rows) >= 2 and len(normal_rows) >= 2:
            promo_avg = float(promo_rows["주문금액"].mean())
            normal_avg = float(normal_rows["주문금액"].mean())
            current_promo = promotion_label(row)
            promo_name = current_promo if current_promo != "-" else str(promo_rows["프로모션명"].mode().iloc[0])
            if normal_avg > 0 and promo_avg >= normal_avg * 1.3:
                add(84, "프로모션", f"{promo_name} 평균 {compact_money(promo_avg)} 대비 일반 운영 기간 평균은 {compact_money(normal_avg)}으로 프로모션 의존도가 높은 상품", f"프로모션 {len(promo_rows)}회 / 일반 {len(normal_rows)}회", "보통")
                risks.append("프로모션 의존")
            elif promo_avg > 0 and normal_avg >= promo_avg * 0.85:
                add(76, "프로모션", f"일반 운영 기간에도 평균 {compact_money(normal_avg)}을 기록해 프로모션 의존도가 낮은 상품", f"프로모션 {len(promo_rows)}회 / 일반 {len(normal_rows)}회", "높음" if len(normal_rows) >= 3 else "보통")

    # V4.4.89: 단순 기울기보다 타겟 변경에 따른 일시적 저성과와 회복을 우선 해석
    _target_recovery = {}
    _target_recovery = _v4489_target_aware_recovery(cumulative)
    if _target_recovery:
        add(96, "원인 분석", _target_recovery["sentence"], _target_recovery["evidence"], "높음")

    # 가격 경쟁력 및 탄력성: 비율보다 고객 체감 차액을 우선 표시하고 성과와 교차 해석
    lowest = float(row.get("발송일 최저가", 0) or 0)
    price_eval = _daily_price_competitiveness(current_price, lowest)
    if price_eval:
        price_diff = lowest - current_price
        _same_recent_price = False
        if not prior.empty and current_price > 0 and "멤버십혜택가" in prior.columns:
            _last_price_for_compare = float(prior.iloc[-1].get("멤버십혜택가", 0) or 0)
            _same_recent_price = _last_price_for_compare > 0 and abs(current_price - _last_price_for_compare) < 1
        if _same_recent_price and amount < 2_000_000:
            add(91, "가격·성과", f"멤버십 혜택가 {fmt_num(current_price)}원으로 최근 운영과 동일 가격 유지 → 가격 변화보다 상품 경쟁력과 타겟·SEG 적합도 영향 점검 필요", "최근 동일 상품 가격 및 현재 주문금액 기준", "높음")
        elif price_eval["level"] == "strong":
            if amount < 2_000_000:
                add(90, "가격·성과", f"멤버십 혜택가 {fmt_num(current_price)}원으로 발송일 비교 최저가보다 {fmt_num(price_diff)}원 저렴한 가격 경쟁력을 확보했음에도 금번 {compact_money(amount)}에 그쳐, 가격 외 상품·타겟 적합도 점검이 필요", "발송일 최저가 및 현재 주문금액 기준", "높음")
            elif not prior.empty and float(prior["주문금액"].mean()) > 0 and amount <= float(prior["주문금액"].mean()) * 0.7:
                past_avg_price_cross = float(prior["주문금액"].mean())
                add(90, "가격·성과", f"발송일 비교 최저가보다 {fmt_num(price_diff)}원 저렴한 가격 경쟁력을 확보했음에도 금번 {compact_money(amount)}으로 과거 평균 {compact_money(past_avg_price_cross)} 대비 성과가 낮아 추가 할인보다 운영 간격·타겟 적합도 점검 우선", "가격 경쟁력 + 과거 평균 성과 교차 기준", "높음")
            else:
                add(88, "가격", f"멤버십 혜택가 {fmt_num(current_price)}원으로 발송일 비교 최저가보다 {fmt_num(price_diff)}원 저렴해 높은 가격 경쟁력을 확보", "발송일 최저가 기준", "높음")
        elif price_eval["level"] == "moderate":
            add(82, "가격", f"멤버십 혜택가 {fmt_num(current_price)}원은 발송일 비교 최저가보다 {fmt_num(price_diff)}원 저렴해 가격 우위는 있으나 차별화 폭 제한", "발송일 최저가 기준", "높음")
        elif price_eval["level"] == "same":
            diff_abs = abs(price_diff)
            add(84 if amount < 2_000_000 else 72, "가격", f"멤버십 혜택가 {fmt_num(current_price)}원은 발송일 비교 최저가와 {fmt_num(diff_abs)}원 차이로 사실상 동일한 수준, 가격 차별화 제한", "발송일 최저가 ±1% 이내", "높음")
            if amount < 2_000_000:
                risks.append("가격 차별화 제한")
        elif amount < 2_000_000:
            add(80, "가격 위험", f"멤버십 혜택가 {fmt_num(current_price)}원은 발송일 비교 최저가보다 {fmt_num(abs(price_diff))}원 높고 성과도 제한적이어서 가격 조건 재점검이 필요", "발송일 최저가 대비 가격 열위", "높음")
            risks.append("가격 경쟁력 미확보")
    if not prior.empty and current_price > 0:
        last = prior.iloc[-1]
        last_price, last_amount = float(last.get("멤버십혜택가", 0) or 0), float(last.get("주문금액", 0) or 0)
        if last_price > 0 and last_amount > 0 and current_price > last_price and amount >= last_amount * 0.9:
            _price_ratio = amount / last_amount
            if _price_ratio >= 1.2:
                _price_msg = f"직전 대비 혜택가가 {fmt_num(current_price-last_price)}원 상승했음에도 주문금액은 직전 대비 {(_price_ratio-1)*100:.0f}% 증가해 가격 인상 영향 제한 가능성 확인"
            else:
                _price_msg = f"직전 대비 혜택가가 {fmt_num(current_price-last_price)}원 상승했으나 주문금액은 직전의 {_price_ratio*100:.0f}% 수준으로 유지돼 가격 인상 영향 제한 가능성 확인"
            add(85, "가격 탄력성", _price_msg, "직전 운영 비교", "보통")
        price_rows = cumulative[(pd.to_numeric(cumulative.get("멤버십혜택가", 0), errors="coerce") > 0) & (cumulative["주문금액"] > 0)] if "멤버십혜택가" in cumulative.columns else pd.DataFrame()
        if len(price_rows) >= 4 and price_rows["멤버십혜택가"].nunique() >= 2:
            corr = price_rows[["멤버십혜택가", "주문금액"]].corr().iloc[0,1]
            if pd.notna(corr) and corr <= -0.6:
                add(74, "가격 탄력성", "가격 상승 구간에서 주문금액이 함께 하락하는 경향이 뚜렷해 가격 민감형 상품으로 판단됩니다.", f"가격-매출 상관계수 {corr:.2f}", "보통")
                risks.append("가격 민감형")

    # 피로도·희소성
    if not prior.empty and pd.notna(current_date):
        last = prior.iloc[-1]
        gap, last_amount = int((current_date-last["_date"]).days), float(last.get("주문금액", 0) or 0)
        if gap <= 21 and last_amount > 0:
            ratio = amount / last_amount
            past_avg_for_fatigue = float(prior["주문금액"].mean()) if not prior.empty else 0
            last_target = target_label(last)
            last_base_target = base_target_label(last)
            current_base_target = base_target_label(row)
            target_changed = bool(last_base_target and current_base_target and last_base_target != current_base_target)
            seg_changed = bool(
                not target_changed
                and last_base_target
                and current_base_target
                and last_base_target == current_base_target
                and last_target
                and current_target
                and last_target != current_target
            )
            if target_changed:
                from_target = last_base_target or last_target
                to_target = current_base_target or current_target
                direction = "증가" if ratio >= 1 else "감소"
                sentence = (
                    f"직전 운영 대비 주문금액 {direction} 확인 → 운영 타겟이 {from_target}에서 {to_target}으로 변경돼 "
                    "동일 조건 직접 비교에는 한계 → 타겟별 반응 차이 추가 확인 필요"
                )
                add(94, "타겟 비교", sentence, "직전 운영 타겟 변경", "높음")
            elif seg_changed:
                last_seg = clean_identifier_value(last.get("SEG", ""))
                current_seg = clean_identifier_value(row.get("SEG", ""))
                direction = "증가" if ratio >= 1 else "감소"
                sentence = (
                    f"직전 운영 대비 주문금액 {direction} 확인 → 동일한 {current_base_target} 타겟 내 "
                    f"SEG{last_seg or '-'}에서 SEG{current_seg or '-'}로 변경 운영 → SEG별 반응 차이 추가 확인 필요"
                )
                add(94, "SEG 비교", sentence, "동일 타겟 내 직전 SEG 변경", "높음")
            elif ratio >= 0.8 and amount >= 2_000_000 and (past_avg_for_fatigue <= 0 or amount >= past_avg_for_fatigue * 0.7):
                if ratio >= 1.2:
                    _fatigue_msg = f"직전 운영 후 {gap}일 만에 재편성했음에도 주문금액이 직전 대비 {(ratio-1)*100:.0f}% 증가해 단기 반복 편성에서도 성과 확대 확인"
                else:
                    _fatigue_msg = f"직전 운영 후 {gap}일 만에 재편성했음에도 주문금액이 직전의 {ratio*100:.0f}% 수준으로 유지돼 단기 반복에 따른 추가 하락 제한"
                add(80, "운영 피로도", _fatigue_msg, "동일 타겟 직전 운영 비교", "보통")
            elif ratio < 0.75:
                add(83, "운영 위험", f"동일 타겟 직전 운영 후 {gap}일 만의 재편성에서 주문금액이 직전 대비 {(1-ratio)*100:.0f}% 감소해 미편성 기간 부여가 필요", "동일 타겟 직전 운영 비교", "보통")
                risks.append("단기 반복 피로도")
        elif gap >= 45 and amount >= 3_000_000:
            add(81, "운영 희소성", f"직전 운영 후 {gap}일 만의 재편성에서 {compact_money(amount)}을 기록해 장기간 미운영 후에도 우수한 반응이 확인", "재편성 간격 기준", "보통")
    recent90 = cumulative[cumulative["_date"] >= current_date-pd.Timedelta(days=90)] if pd.notna(current_date) else cumulative
    if summary["운영횟수"] >= 1 and 2 <= len(recent90) <= 3 and float(recent90["주문금액"].mean()) >= 3_000_000:
        add(78, "운영 희소성", f"최근 3개월간 {len(recent90)}회 제한적으로 운영했음에도 평균 {compact_money(recent90['주문금액'].mean())}을 기록해 추가 운영 여력 확인", "최근 90일 기준", "보통")

    # 시즌·생애주기·포지션
    season_words = ["선풍기", "에어컨", "서큘레이터", "우양산", "래쉬가드", "삼계탕", "장어", "아이스크림", "제습기", "냉감"]
    if any(word in name for word in season_words) and grade in ["핵심 상품", "우수 상품"]:
        add(71, "시즌", "시즌 수요가 반영된 우수 성과로 수요 유지 기간 내 추가 운영 검토", "상품명 시즌 키워드 기준", "참고")
    avg_all = float(cumulative["주문금액"].mean()) if not cumulative.empty else amount
    if len(cumulative) >= 5:
        trend = linear_trend_rate(cumulative.tail(8)["주문금액"])
        if trend >= 0.08:
            add(79, "생애주기", "중기 추세 상승 확인, 운영 비중 확대 검토", f"최근 최대 8회 추세율 {trend:.2f}", "보통")
        elif trend <= -0.08 and not _target_recovery:
            _same_base = cumulative[cumulative.apply(base_target_label, axis=1).eq(base_target_label(row))].tail(5)
            _same_target_trend = linear_trend_rate(_same_base["주문금액"]) if len(_same_base) >= 3 else 0.0
            if len(_same_base) >= 3 and _same_target_trend <= -0.08:
                add(77, "생애주기", "동일 타겟 기준 최근 성과가 완만하게 낮아져 가격·구성·운영 간격 변화 여부를 함께 점검할 필요가 있습니다.", "동일 타겟 최근 최대 5회 기준", "보통")
                risks.append("생애주기 하락 전환")
    if len(cumulative) >= 5 and avg_all >= 5_000_000:
        add(91, "상품 포지션", f"누적 {len(cumulative)}회 평균 {compact_money(avg_all)}을 기록한 반복 검증형 대표 매출 견인 상품", f"누적 {len(cumulative)}회", "높음")
    elif summary["운영횟수"] == 0 and amount >= 3_000_000:
        add(83, "상품 포지션", "첫 운영에서 우수한 주문금액을 기록한 신규 성장 상품으로 추가 TEST가 필요", "신규 1회", "참고")

    # MMS 메인 상품 적합도는 반복 부진 근거가 충분할 때만 강하게 판단
    if not critical_issue and len(cumulative) >= 3:
        recent_normal = cumulative[~cumulative.apply(is_promotional, axis=1)].tail(3)
        if len(recent_normal) >= 3 and float(recent_normal["주문금액"].mean()) < 1_000_000:
            add(108, "상품 적합도", f"최근 일반기간 3회 평균이 {compact_money(recent_normal['주문금액'].mean())}으로 반복 운영에서도 성과 개선이 제한적이어서 MMS 메인 상품 적합도 낮음", "일반기간 최근 3회", "높음")
            risks.append("MMS 메인 적합도 낮음")

    # 시즌성·마케팅 캘린더
    if season_ctx:
        add(86 if summary["운영횟수"] == 0 else 78, "시즌성",
            f"{season_ctx['context']} 상품이나 금번 {compact_money(amount)}으로 시즌 수요가 실제 구매로 충분히 연결되지 않은 흐름 확인" if amount < 1_000_000 else f"{season_ctx['context']} 상품으로 시즌 수요 활용 가능성 확인",
            f"{pd.to_datetime(current_date).month:02d}월 마케팅 캘린더 및 상품 속성 기준" if pd.notna(current_date) else "월 미확인 · 마케팅 캘린더 및 상품 속성 기준", "보통")

    # 다음 운영 제안: 분석 결과를 실제 편성 액션으로 연결합니다.
    current_promo_name = promotion_label(row)
    recent_gap = None
    if not prior.empty and pd.notna(current_date):
        recent_gap = int((current_date - prior.iloc[-1]["_date"]).days)

    if critical_issue:
        action_sentence = "운영 이슈 해소 후 동일 상품·동일 타겟으로 재TEST하여 정상 성과를 다시 확인하는 것이 필요"
        action_evidence = "운영 이슈 영향으로 성과 판단 보류"
    elif "MMS 메인 적합도 낮음" in risks:
        action_sentence = "반복 부진이 확인된 만큼 MMS 메인 편성은 축소하고, 가격·구성 또는 타겟 조건이 개선된 경우에만 선택적으로 재TEST하는 것이 필요"
        action_evidence = "일반기간 최근 3회 반복 부진"
    elif "가격 경쟁력 미확보" in risks:
        action_sentence = "현재 가격 조건에서는 재편성 우선순위를 낮추고, 발송일 비교 최저가 대비 유의미한 가격 경쟁력 또는 구성 혜택을 확보한 뒤 재TEST하는 것이 필요"
        action_evidence = "발송일 최저가 대비 1% 초과 가격 열위"
    elif summary["운영횟수"] == 0 and amount < 1_000_000:
        action_sentence = (f"신규 첫 운영에서 {compact_money(amount)}을 기록하며 초기 구매 반응은 제한적으로 확인되었습니다. "
                           "운영 기준상 100만원 미만 상품은 추가 재편성을 진행하지 않는 것이 적절합니다.")
        action_evidence = "신규 첫 운영 + 100만원 미만 운영 기준"
    elif summary["운영횟수"] == 0 and amount >= 2_000_000 and season_ctx:
        action_sentence = f"신규 첫 운영에서 {compact_money(amount)}을 기록해 기본 판매 가능성을 확인 {season_ctx['context']}인 만큼 동일 타겟 또는 미발송 SEG로 1회 추가 TEST해 시즌 내 성과 확장 여부를 확인하는 것이 좋습니다."
        action_evidence = "신규 첫 운영 + 안정 이상 성과 + 시즌 적합성"
    elif "프로모션 의존" in risks:
        action_sentence = f"일반기간 확대보다 {current_promo_name if current_promo_name != '-' else '프로모션'} 기간 우선 편성하고, 일반기간 운영은 가격·구성 보강 시 선택적으로 검토하는 것이 필요"
        action_evidence = "프로모션·일반기간 평균 비교"
    elif "최근 성과 둔화" in risks and amount < 2_000_000:
        action_sentence = "절대 매출과 과거 평균 대비 성과가 모두 낮아 단기 반복 편성 효율 제한 → 과거 고성과 타겟·가격·시즌 조건 확인 후 재TEST → 동일 조건 반복 편성 제외"
        action_evidence = "절대 성과 + 과거 평균 동시 부진"
    elif "단기 반복 피로도" in risks or (recent_gap is not None and recent_gap <= 21 and amount < 3_000_000):
        action_sentence = "단기 반복 편성은 줄이고 최소 2~3주 미편성 기간 후 기존 우수 타겟 중심으로 재편성하는 것이 필요"
        action_evidence = "최근 운영 간격 및 성과 하락 기준"
    elif amount >= 5_000_000:
        if same_target.empty:
            current_base_target = base_target_label(row)
            same_base_prior = prior[prior.apply(base_target_label, axis=1).eq(current_base_target)] if (not prior.empty and current_base_target) else prior.iloc[0:0]
            if not same_base_prior.empty:
                seg_value = clean_identifier_value(row.get("SEG", ""))
                seg_text = f"SEG{seg_value}" if seg_value else "신규 SEG"
                action_sentence = f"금번 {current_base_target} 내 {seg_text}의 우수 반응을 바탕으로 동일 SEG 1회 추가 검증 후 다른 미발송 SEG 확대를 검토하는 것이 좋습니다."
                action_evidence = "동일 타겟군 내 신규 SEG 핵심 상품 성과"
            else:
                action_sentence = f"금번 {current_target or '신규 타겟'}의 우수 반응을 바탕으로 동일 타겟 1회 추가 검증 후 미발송 SEG 확대를 검토하는 것이 좋습니다."
                action_evidence = "신규 타겟 핵심 상품 성과"
        else:
            action_sentence = f"{current_target or '현재 우수 타겟'} 중심의 핵심 재편성 상품으로 유지하고, 운영 간격을 관리하며 미발송 SEG 확대를 검토하는 것이 좋습니다."
            action_evidence = "핵심 상품 및 타겟 실적 기준"
    elif amount >= 3_000_000:
        action_sentence = f"{current_target or '현재 타겟'}에 우선 재편성해 성과를 한 차례 더 확인하고, 유사 실적이 유지되면 운영 비중 확대를 검토하는 것이 좋습니다."
        action_evidence = "우수 상품 기준"
    elif amount >= 2_000_000:
        if price_eval and price_eval.get("level") == "strong":
            action_sentence = "가격 경쟁력을 확보한 상태에서 안정 수준의 성과를 기록한 만큼 동일 조건 또는 미발송 SEG로 1회 추가 TEST해 250만원 이상 성과 재현 여부를 확인하는 것이 좋습니다."
            action_evidence = "안정 상품 + 유의미한 가격 경쟁력"
        else:
            action_sentence = "동일 조건으로 1회 추가 TEST하되 가격·타겟 조건을 함께 점검하고 250만원 이상 성과가 재현되는지 확인한 뒤 확대 여부를 판단하는 것이 좋습니다."
            action_evidence = "안정 상품 및 목표 250만원 기준"
    elif amount >= 1_000_000:
        action_sentence = "관찰 수준 확인 → 가격·타겟·전시순서 중 1개 조건 변경 후 1회 재TEST → 200만원 이상 회복 시 재편성 확대 → 미달 시 우선순위 하향"
        action_evidence = "관찰 상품 기준"
    else:
        action_sentence = "현재 조건의 반복 편성은 지양하고, 가격·구성·타겟 중 개선 가능한 조건을 먼저 확보한 뒤 재TEST 여부를 판단하는 것이 필요"
        action_evidence = "부진 상품 기준"

    # 중요도·중복 제어: 분석 5개 + 다음 운영 제안 1개로 최대 6개를 유지합니다.
    # 역대 최고/연속 성장처럼 더 강한 성과 해석이 있으면 단순 "금번 성과" 문장은 중복 제거
    has_strong_performance_story = any(
        category in {"성과", "성장 추세"} and ("역대 최고" in sentence or "연속 성장" in sentence)
        for _, category, sentence, _, _ in insights
    )
    if has_strong_performance_story:
        insights = [item for item in insights if item[1] != "금번 성과"]
    # 신규/유사신규 전용 인사이트가 있으면 일반 '금번 성과' 문장은 중복 제거
    if _new_product_insight:
        insights = [item for item in insights if item[1] != "금번 성과"]

    insights = sorted(insights, key=lambda x: (-x[0], x[1]))
    selected, category_count = [], {}
    for _, category, sentence, evidence, confidence in insights:
        if any(item["sentence"] == sentence for item in selected) or category_count.get(category, 0) >= 1:
            continue
        item_type = "risk" if category in {"운영 위험", "가격 위험", "타겟 위험", "상품 적합도", "운영 이슈"} or "낮" in sentence or "저조" in sentence or "아쉬" in sentence else "fact"
        selected.append({"category": category, "sentence": sentence, "evidence": evidence, "confidence": confidence, "type": item_type})
        category_count[category] = 1
        if len(selected) >= 5:
            break
    if not selected:
        selected.append({"category": "운영", "sentence": f"금번 {current_target or '운영 타겟'}에서 {compact_money(amount)}을 기록했으며 추가 이력 축적 후 판단이 필요", "evidence": "현재 1회", "confidence": "참고", "type": "fact"})

    # V4.4.64: agreed daily decision engine is connected to the ACTUAL output path.
    # Rich facts above are preserved; only the final action is overridden when the
    # agreed precedence produces a more specific decision.
    _compare_lowest = None
    for _c in ["발송일 비교 최저가", "비교최저가", "네이버최저가", "최저가"]:
        if _c in row.index:
            _compare_lowest = row.get(_c)
            break
    _prior_amounts = pd.to_numeric(prior["주문금액"], errors="coerce").dropna() if (not prior.empty and "주문금액" in prior.columns) else pd.Series(dtype=float)
    _historical_avg = float(_prior_amounts.mean()) if not _prior_amounts.empty else 0.0
    _issue_text = " ".join(sorted(issue_types)) + " " + str(issue.get("메모", "") or "")
    _v4464_action = _v4464_daily_action(
        order_amount=amount,
        is_first_run=(summary["운영횟수"] == 0),
        benefit_price=current_price,
        compare_lowest=_compare_lowest,
        historical_avg=_historical_avg,
        run_count=summary["운영횟수"],
        issue_text=_issue_text,
        product_type=_ptype_raw,
    )
    if _v4464_action:
        action_sentence = _v4464_action
        action_evidence = action_evidence or "일일 인사이트 통합 판단 기준"

    selected.append({
        "category": "다음 운영 제안",
        "sentence": f"다음 운영 제안: {action_sentence}",
        "evidence": action_evidence,
        "confidence": "높음" if critical_issue or summary["운영횟수"] >= 3 else "참고",
        "type": "action",
    })

    # V4.4.77: daily insight semantic polish
    # 신규 첫 TEST / 가격 경쟁력 확보 관찰상품 / 시즌 저성과 문장의 액션 정합성 보강
    _is_first_run_final = bool(summary.get("운영횟수", 0) == 0)
    _amount_final = float(amount or 0)
    _has_price_advantage_final = any(
        ("최저가보다" in str(x.get("sentence", "")) and "저렴" in str(x.get("sentence", "")))
        for x in selected
    )
    _is_seasonal_final = any(
        any(k in str(x.get("sentence", "")) for k in ["시즌", "휴가철", "보양식", "냉방", "장마", "폭염"])
        for x in selected
    )

    _prior_count_final = int(summary.get("운영횟수", 0) or 0)
    _last_prior_final = prior.iloc[-1] if not prior.empty else None
    _last_amount_final = float(_last_prior_final.get("주문금액", 0) or 0) if _last_prior_final is not None else 0.0

    for _item in selected:
        _sent = str(_item.get("sentence", ""))

        if _prior_count_final >= 1 and _amount_final < 1_000_000 and _item.get("type") != "action":
            if "신규 첫 TEST" in _sent or ("금번" in _sent and ("구매 반응" in _sent or "그치" in _sent)):
                if _last_amount_final > 0:
                    _delta_pct = ((_amount_final / _last_amount_final) - 1) * 100
                    _direction = "증가" if _delta_pct >= 0 else "감소"
                    _sent = (f"최근 2회 운영에서 {compact_money(_last_amount_final)} → {compact_money(_amount_final)}으로 "
                             f"주문금액 {abs(_delta_pct):.1f}% {_direction} → 다만 최근 2회 모두 100만원 미만으로 성과 제한")
                else:
                    _sent = f"과거 운영 이력이 있는 상품으로 금번 {compact_money(_amount_final)} 기록 → 첫 TEST가 아닌 누적 운영 기준 판단 필요"

        if _is_first_run_final and _amount_final < 1_000_000 and _item.get("type") != "action":
            if ("금번" in _sent and ("구매 반응" in _sent or "그치" in _sent)) and "신규 첫 TEST" not in _sent:
                _sent = f"신규 첫 TEST에서 {compact_money(_amount_final)}으로 초기 구매 반응 제한적"

        # 시즌성은 단순 시즌 문구가 아니라 실제 성과와 교차해 해석
        if _is_seasonal_final and _amount_final < 1_000_000 and _item.get("type") != "action":
            if any(k in _sent for k in ["여름 식품 시즌", "휴가철", "보양식", "가정식 수요"]):
                _sent = (
                    f"여름 휴가철·보양식 수요가 형성되는 시즌 상품이나 금번 {compact_money(_amount_final)}으로 "
                    "시즌 수요가 실제 구매로 충분히 연결되지 않은 흐름 확인"
                )

        if _item.get("type") == "action":
            if 1_000_000 <= _amount_final < 2_000_000 and _has_price_advantage_final:
                _sent = "다음 운영 제안: 가격 경쟁력 유지 → 타겟 또는 전시순서 중 1개 조건 변경 후 1회 재TEST → 200만원 이상 회복 여부 확인 후 추가 편성 판단"
            elif _is_first_run_final and _amount_final < 1_000_000:
                # 실제 첫 운영인 경우에만 첫 TEST 정책 적용
                if "추가 재편성 제외" not in _sent:
                    _sent = "다음 운영 제안: 신규 첫 TEST 100만원 미만으로 추가 재편성 제외"
            elif _prior_count_final >= 1 and _amount_final < 1_000_000:
                _sent = "다음 운영 제안: 최근 2회 모두 100만원 미만으로 추가 재편성 우선순위 하향 → 동일 카테고리 내 검증 상품으로 교체 검토"
                _item["evidence"] = "최근 2회 운영 성과 기준"
            _item["evidence"] = _item.get("evidence") or "상품등급·운영횟수·가격 경쟁력·시즌성 통합 판단"

        _item["sentence"] = _sent

    # V4.4.64: report tone is applied to every actual daily insight sentence.
    for _item in selected:
        _s = _v4464_report_tone(_item.get("sentence", ""))
        _s = _s.replace("다소 아쉬운 실적입니다.", "다소 아쉬운 실적 확인")
        _s = _s.replace("구매 반응이 충분히 확보되지 않았습니다.", "구매 반응 확보 제한")
        _s = _s.replace("가격 민감도가 낮은 흐름입니다.", "가격 민감도가 낮은 흐름 확인")
        _s = re.sub(r"연속 성장했습니다\.?$", "연속 성장 확인", _s)
        _s = re.sub(r"추가 운영 여력이 있습니다\.?$", "추가 운영 여력 확인", _s)
        _s = re.sub(r"검토할 수 있습니다\.?$", "검토 가능", _s)
        _s = re.sub(r"가능합니다\.?$", "가능", _s)
        _s = re.sub(r"필요합니다\.?$", "필요", _s)
        _s = re.sub(r"적절합니다\.?$", "적절", _s)
        _s = re.sub(r"확인됩니다\.?$", "확인", _s)
        _s = re.sub(r"판단됩니다\.?$", "판단", _s)
        _s = re.sub(r"기록\.$", "기록", _s)
        _item["sentence"] = _s

    return {
        "상품명": name,
        "상품등급": grade,
        "인사이트": selected,
        "위험요인": sorted(set(risks)),
        "발송이력": make_product_history_table(row, history, limit=5),
        "운영이슈": issue,
    }


def make_insight(row: pd.Series, history: pd.DataFrame) -> str:
    """상품구분·상품분석에서 사용할 한 줄형 호환 함수입니다."""
    report = generate_insight_report(row, history, get_effective_issue(row))
    sentences = [item["sentence"] for item in report["인사이트"]]
    return f"[{report['상품명']}] " + " > ".join(sentences)

def append_total_and_change_rows(raw: pd.DataFrame, mode: str) -> pd.DataFrame:
    """상세 기간 행 아래에 총합계와 최신 기간 증감을 추가합니다."""
    if raw.empty:
        return raw.copy()

    d = raw.copy()
    total = {
        "_label": "총합계",
        "연도": "",
        "월": "",
        "발송횟수": d["발송횟수"].sum(),
        "상품수": d["상품수"].sum(),
        "URL": d["URL"].sum(),
        "발송건수": d["발송건수"].sum(),
        "클릭수": d["클릭수"].sum(),
        "주문건수": d["주문건수"].sum(),
        "주문수량": d["주문수량"].sum(),
        "주문금액": d["주문금액"].sum(),
    }
    total["반응율(Uniq CTR)"] = total["클릭수"] / total["발송건수"] if total["발송건수"] else 0
    total["객단가"] = total["주문금액"] / total["주문건수"] if total["주문건수"] else 0
    total["클릭 CVR"] = total["주문건수"] / total["클릭수"] if total["클릭수"] else 0
    total["발송 CVR"] = total["주문건수"] / total["발송건수"] if total["발송건수"] else 0
    total["클릭당매출(RPC)"] = total["주문금액"] / total["클릭수"] if total["클릭수"] else 0
    total["발송대비매출(SPM)"] = total["주문금액"] / total["발송건수"] if total["발송건수"] else 0
    total["발송당매출(발송횟수)"] = total["주문금액"] / total["발송횟수"] if total["발송횟수"] else 0

    change = {"_label": "증감", "연도": "", "월": ""}
    numeric_cols = [
        "발송횟수", "상품수", "URL", "발송건수", "클릭수",
        "주문건수", "주문수량", "주문금액", "객단가",
        "클릭당매출(RPC)", "발송대비매출(SPM)", "발송당매출(발송횟수)"
    ]
    rate_cols = ["반응율(Uniq CTR)", "클릭 CVR", "발송 CVR"]

    if len(d) >= 2:
        cur, prev = d.iloc[-1], d.iloc[-2]
        for col in numeric_cols:
            if col in d.columns:
                change[col] = (cur[col] - prev[col]) / abs(prev[col]) if prev[col] else pd.NA
        for col in rate_cols:
            if col in d.columns:
                change[col] = cur[col] - prev[col]
    else:
        for col in numeric_cols + rate_cols:
            change[col] = pd.NA

    return pd.concat([d, pd.DataFrame([total, change])], ignore_index=True)


def format_home_table_with_summary(df: pd.DataFrame, mode: str) -> pd.DataFrame:
    """홈 표 전용: 일반행 + 총합계 + 증감 행."""
    detail = df.copy()
    if not detail.empty:
        if mode == "Weekly":
            # 주간은 연도를 먼저, 같은 연도 안에서는 실제 주차 숫자를 기준으로 정렬합니다.
            detail = detail.sort_values(
                [c for c in ["연도", "_sort2", "_label"] if c in detail.columns],
                kind="stable",
            )
        else:
            # 월별·일별은 YYYY-MM / YYYY-MM-DD 형태의 구분값을 기준으로 정렬합니다.
            detail = detail.sort_values("_label", kind="stable")

    raw = append_total_and_change_rows(detail, mode)
    if raw.empty:
        return raw

    label_name = {"Monthly": "구분", "Weekly": "구분", "Daily": "구분"}[mode]
    raw = raw.rename(columns={"_label": label_name})

    if mode == "Monthly":
        order = [
            label_name, "연도", "월", "발송횟수", "상품수", "URL", "발송건수", "클릭수",
            "반응율(Uniq CTR)", "주문건수", "주문수량", "주문금액", "객단가",
            "클릭 CVR", "발송 CVR", "클릭당매출(RPC)",
            "발송대비매출(SPM)", "발송당매출(발송횟수)"
        ]
    elif mode == "Weekly":
        order = [
            label_name, "연도", "발송횟수", "상품수", "URL", "발송건수", "클릭수",
            "반응율(Uniq CTR)", "주문건수", "주문수량", "주문금액", "객단가",
            "클릭 CVR", "발송 CVR", "클릭당매출(RPC)",
            "발송대비매출(SPM)", "발송당매출(발송횟수)"
        ]
    else:
        order = [
            label_name, "연도", "월", "발송횟수", "상품수", "URL", "발송건수", "클릭수",
            "반응율(Uniq CTR)", "주문건수", "주문수량", "주문금액", "객단가",
            "클릭 CVR", "발송 CVR", "클릭당매출(RPC)", "발송대비매출(SPM)"
        ]

    view = raw[[c for c in order if c in raw.columns]].copy()

    # pandas 최신 버전에서는 숫자형 열에 "5.7%" 같은 문자열을 다시 대입할 수 없으므로
    # 화면 표시용 데이터프레임 전체를 object 형식으로 변환합니다.
    view = view.astype("object")

    # 숫자 월의 표기만 두 자리로 통일합니다. 내부 집계값은 정수 그대로입니다.
    if "월" in view.columns:
        view["월"] = view["월"].map(
            lambda value: f"{int(float(value)):02d}" if pd.notna(value) and str(value).strip() not in {"", "-"} and 1 <= float(value) <= 12 else "-"
        )

    change_mask = view[label_name].astype(str).eq("증감")

    # 일반행/총합계 포맷
    for col in ["반응율(Uniq CTR)", "클릭 CVR", "발송 CVR"]:
        if col in view.columns:
            view.loc[~change_mask, col] = view.loc[~change_mask, col].map(fmt_pct)
            view.loc[change_mask, col] = view.loc[change_mask, col].map(
                lambda x: change_label(x, pp=True)
            )

    for col in [
        "발송횟수", "상품수", "URL", "발송건수", "클릭수",
        "주문건수", "주문수량", "주문금액", "객단가",
        "클릭당매출(RPC)", "발송당매출(발송횟수)"
    ]:
        if col in view.columns:
            view.loc[~change_mask, col] = view.loc[~change_mask, col].map(fmt_num)
            view.loc[change_mask, col] = view.loc[change_mask, col].map(change_label)

    if "발송대비매출(SPM)" in view.columns:
        view.loc[~change_mask, "발송대비매출(SPM)"] = (
            view.loc[~change_mask, "발송대비매출(SPM)"].map(lambda x: f"{float(x):.1f}")
        )
        view.loc[change_mask, "발송대비매출(SPM)"] = (
            view.loc[change_mask, "발송대비매출(SPM)"].map(change_label)
        )

    return view.rename(columns={"발송당매출(발송횟수)": "1회 주문금액"})


def merge_lowest_price(product_df: pd.DataFrame, lowest_df: pd.DataFrame | None = None) -> pd.DataFrame:
    """상품 RAW의 '발송일 최저가' 컬럼을 직접 사용합니다."""
    d = product_df.copy()

    if "발송일 최저가" in d.columns:
        d["최저가"] = num(d["발송일 최저가"])
        d.loc[d["최저가"] <= 0, "최저가"] = pd.NA
        d["가격차이"] = d["최저가"] - d["멤버십혜택가"]
        d["최저가 확보"] = d.apply(
            lambda r: (
                "확보" if pd.notna(r.get("최저가")) and r["멤버십혜택가"] < r["최저가"]
                else (
                    "동일가" if pd.notna(r.get("최저가")) and r["멤버십혜택가"] == r["최저가"]
                    else ("미확보" if pd.notna(r.get("최저가")) else "")
                )
            ),
            axis=1,
        )
        return d

    # 과거 파일 호환: 발송일 최저가 컬럼이 없으면 공란 처리
    d["최저가"] = pd.NA
    d["가격차이"] = pd.NA
    d["최저가 확보"] = ""
    return d


def _weekly_send_type_series(df: pd.DataFrame) -> pd.Series:
    """주간 그래프에서 MMS/RCS 색상을 구분하기 위한 발송유형을 반환합니다."""
    if df is None or df.empty:
        return pd.Series(dtype="object")

    def _normalize(value) -> str:
        raw = str(value or "").strip()
        upper = raw.upper()
        if "RCS" in upper or "CAROUSEL" in upper or "캐러셀" in raw:
            return "RCS"
        if "MMS" in upper or "멀티미디어" in raw:
            return "MMS"
        return ""

    channel_col = first_col(df, [
        "발송방식", "발송 방식", "발송채널", "발송 채널", "채널",
        "발송유형", "발송 유형", "메시지유형", "메시지 유형",
        "메시지타입", "메시지 타입", "발송타입", "발송 타입",
    ])
    channel = (
        df[channel_col].map(_normalize)
        if channel_col else pd.Series("", index=df.index, dtype="object")
    )
    text_cols = [
        col for col in ["캠페인명", "캠페인", "소재", "소재명", "메시지명", "발송명"]
        if col in df.columns
    ]
    if text_cols:
        fallback = df[text_cols].fillna("").astype(str).agg(" ".join, axis=1).map(_normalize)
        blank = channel.eq("")
        channel.loc[blank] = fallback.loc[blank]
    return channel.replace("", "MMS")




def _weekly_kpi_channel_series(df: pd.DataFrame) -> pd.Series:
    """주간 핵심 카드 전용 MMS/RCS 판별: RAW '유형' 표기를 포함해 확인합니다."""
    if df is None or df.empty:
        return pd.Series(dtype="object", index=df.index if isinstance(df, pd.DataFrame) else None)

    def _classify(value: object) -> str:
        if pd.isna(value):
            return ""
        raw = str(value).strip()
        upper = raw.upper()
        has_rcs = "RCS" in upper or "CAROUSEL" in upper or "캐러셀" in raw
        has_mms = "MMS" in upper or "멀티미디어" in raw
        # Both in the same value, e.g. "MMS/RCS", isn't decisive.
        if has_rcs and has_mms:
            return ""
        return "RCS" if has_rcs else ("MMS" if has_mms else "")

    inferred = pd.Series("", index=df.index, dtype="object")
    explicit = [
        "발송방식", "발송 방식", "발송채널", "발송 채널", "채널",
        "발송유형", "발송 유형", "발송구분", "발송 구분", "발송형태", "발송 형태",
        "메시지유형", "메시지 유형", "메시지타입", "메시지 타입",
        "발송타입", "발송 타입", "유형",
    ]
    # Prefer specific RAW channel columns, then campaign/material text.
    for col in explicit + ["캠페인명", "캠페인", "소재", "소재명", "메시지명", "발송명"]:
        if col not in df.columns:
            continue
        values = df[col].map(_classify)
        mask = inferred.eq("") & values.ne("")
        inferred.loc[mask] = values.loc[mask]
    # Missing channel metadata follows existing weekly app default (MMS).
    fallback = _weekly_send_type_series(df)
    return inferred.where(inferred.ne(""), fallback).fillna("MMS")


def _weekly_kpi_delta_label(current: dict | None, previous: dict | None, key: str, *, has_previous_data: bool) -> str:
    """채널별 비교값이 없으면 허위 0%p 대신 상태를 명확히 표시합니다."""
    if current is None:
        return "미발송"
    if previous is None:
        return "신규" if has_previous_data else "비교불가"
    # Numeric difference in percentage points is defined only if both denominators exist.
    denominator = "sent" if key == "CTR" else "clicked"
    if current.get(denominator, 0) <= 0 or previous.get(denominator, 0) <= 0:
        return "비교불가"
    return weekly_delta(current[key], previous[key], pp=True)

def _weekly_channel_ctr_cvr_metrics(df: pd.DataFrame) -> dict[str, dict[str, float] | None]:
    """주간 핵심실적: 전체/MMS/RCS, 유니크 클릭 수 기준 가중 CTR·클릭 CVR."""
    result = {"전체": None, "MMS": None, "RCS": None}
    if df is None or df.empty:
        return result
    send_col = first_col(df, ["발송 성공 건수", "총 발송 건수"])
    click_col = first_col(df, ["클릭 수(uniq)", "클릭 수"])
    if not send_col or not click_col or "주문건수" not in df.columns:
        return result
    channels = _weekly_kpi_channel_series(df)
    for channel in ("전체", "MMS", "RCS"):
        subset = df if channel == "전체" else df.loc[channels.eq(channel)]
        if subset.empty:
            continue
        sent = float(pd.to_numeric(subset[send_col], errors="coerce").fillna(0).sum())
        clicked = float(pd.to_numeric(subset[click_col], errors="coerce").fillna(0).sum())
        orders = float(pd.to_numeric(subset["주문건수"], errors="coerce").fillna(0).sum())
        result[channel] = {
            "CTR": clicked / sent if sent > 0 else 0.0,
            "CVR": orders / clicked if clicked > 0 else 0.0,
            "sent": sent,
            "clicked": clicked,
        }
    return result

def _weekly_core_hover_actual_product_count(
    send_rows: pd.DataFrame,
    product_rows: pd.DataFrame | None,
    date_value,
    time_value: str,
    channel: str,
    target: str,
) -> int | None:
    """가능한 경우 해당 발송의 상품 RAW에서 실제 편성 슬롯 수를 확인합니다.

    일시가 같은 여러 채널/타겟이 섞여 있으면, 소재·유형·타겟 중
    확인 가능한 구분 없이 다른 채널 상품을 가져오지 않습니다.
    """
    if product_rows is None or product_rows.empty:
        return None
    product = product_rows.copy()
    source_date = first_col(product, ["_date", "발송일", "날짜", "일자"])
    source_time = first_col(product, ["시간대", "발송시간", "시간"])
    if not source_date or not source_time or pd.isna(date_value) or not time_value:
        return None
    candidate_dates = pd.to_datetime(product[source_date], errors="coerce").dt.normalize()
    candidate_times = product[source_time].map(_v4482_time_key)
    product = product.loc[
        candidate_dates.eq(pd.Timestamp(date_value).normalize())
        & candidate_times.eq(time_value)
    ].copy()
    if product.empty:
        return None

    # 같은 시각의 서로 다른 채널/타겟 자료가 섞일 수 있으므로 선행 발송을 확인합니다.
    send_date = pd.to_datetime(send_rows.get("_date"), errors="coerce").dt.normalize()
    send_time_col = first_col(send_rows, ["시간대", "발송시간", "시간"])
    send_times = (send_rows[send_time_col].map(_v4482_time_key) if send_time_col
                  else pd.Series("", index=send_rows.index))
    same_time_sends = send_rows.loc[send_date.eq(pd.Timestamp(date_value).normalize())
                                    & send_times.eq(time_value)].copy()
    same_time_channels = _weekly_kpi_channel_series(same_time_sends)
    channel_mixed = same_time_channels.nunique() > 1

    # 소재가 양쪽에 존재하면 원본과 일치하는 소재만 우선 연결합니다.
    product_material_col = first_col(product, ["소재", "소재명"])
    send_material_col = first_col(same_time_sends, ["소재", "소재명"])
    matched_material = False
    if product_material_col and send_material_col:
        channel_sends = same_time_sends.loc[same_time_channels.eq(channel)]
        send_materials = set(channel_sends[send_material_col].fillna("").astype(str)
                             .str.strip().str.casefold()) - {""}
        if send_materials:
            product_materials = product[product_material_col].fillna("").astype(str).str.strip().str.casefold()
            keep = product_materials.isin(send_materials)
            if keep.any():
                product = product.loc[keep].copy()
                matched_material = True

    # 상품 RAW에 명시된 MMS/RCS 표시를 우선 사용합니다.
    product_hints = _monthly_channel_hints(product)
    has_channel_hint = product_hints.isin(["MMS", "RCS"]).any()
    if has_channel_hint:
        product = product.loc[product_hints.eq(channel)].copy()
        if product.empty:
            return None
    elif channel_mixed and not matched_material:
        # 동일 시각 MMS+RCS이고 상품 RAW에 구분 근거가 없을 때 임의 배정하지 않습니다.
        return None

    # 성별/연령 정보가 있는 RAW는 해당 타겟만 남깁니다.
    product_gender_col = first_col(product, ["성별"])
    product_age_col = first_col(product, ["연령"])
    target_matched = False
    if product_gender_col and product_age_col:
        genders = (product[product_gender_col].fillna("").astype(str).str.strip()
                   .replace({"남자": "남성", "남": "남성", "여자": "여성", "여": "여성"}))
        ages = product[product_age_col].map(clean_identifier_value).astype(str).str.strip()
        explicit = genders.ne("") & ages.ne("")
        if explicit.any():
            mask = (genders + " " + ages).str.strip().eq(target)
            if not mask.any():
                return None
            product = product.loc[mask].copy()
            target_matched = True
    if not target_matched and not matched_material:
        gender_col = first_col(same_time_sends, ["성별"])
        age_col = first_col(same_time_sends, ["연령"])
        if gender_col and age_col:
            genders = same_time_sends[gender_col].fillna("").astype(str).str.strip()
            ages = same_time_sends[age_col].map(clean_identifier_value).astype(str).str.strip()
            targets = (genders + " " + ages).str.strip()
            if targets[targets.ne("")].nunique() > 1:
                return None

    # 상품 RAW의 전시순서가 있으면 슬롯 수를, 없으면 상품 식별자로 고유 개수를 셉니다.
    if "전시순서" in product.columns:
        display_order = product["전시순서"].fillna("").astype(str).str.strip()
        valid_order = ~display_order.str.lower().isin(["", "nan", "none", "합계", "0", "0.0"])
        if valid_order.all():
            return int(display_order.nunique())
    for column in ["쇼라코드", "알파코드", "상품명"]:
        if column in product.columns:
            ids = product[column].fillna("").astype(str).str.strip()
            ids = ids[~ids.str.lower().isin(["", "nan", "none"])]
            if not ids.empty:
                return int(ids.nunique())
    return int(len(product)) if not product.empty else None


def _weekly_core_channel_hover_rows(
    df: pd.DataFrame, product_rows: pd.DataFrame | None = None
) -> dict[str, list[dict]]:
    """주간 핵심실적의 전체/MMS/RCS hover: 날짜·시간·타겟 단위로 발송 통계를 집계합니다.

    분할 발송 행은 같은 일시·타겟·채널에서 합산합니다.
    상품수는 상품 RAW의 실제 편성 수를 우선하며, RCS의 4개 표기 오류는
    3개 캐러셀 운영 기준으로 보정합니다(원본에서 다르게 확인되면 원본 우선).
    클릭수는 핵심 KPI와 동일한 유니크 클릭 수 컬럼을 우선 사용합니다.
    """
    result = {"전체": [], "MMS": [], "RCS": []}
    if df is None or df.empty:
        return result
    send_col = first_col(df, ["발송 성공 건수", "총 발송 건수"])
    click_col = first_col(df, ["클릭 수(uniq)", "클릭 수"])
    if not send_col or not click_col:
        return result

    work = pd.DataFrame(index=df.index)
    work["_channel"] = _weekly_kpi_channel_series(df)
    date_source = df["_date"] if "_date" in df.columns else (
        df[first_col(df, ["발송일", "날짜", "일자"])]
        if first_col(df, ["발송일", "날짜", "일자"]) else pd.Series(pd.NaT, index=df.index)
    )
    work["_date"] = pd.to_datetime(date_source, errors="coerce").dt.normalize()
    time_col = first_col(df, ["시간대", "발송시간", "시간"])
    work["_time"] = (
        df[time_col].map(_v4482_time_key).fillna("") if time_col
        else pd.Series("", index=df.index, dtype="object")
    )
    gender = (
        df["성별"].fillna("").astype(str).str.strip()
        .replace({"남자": "남성", "남": "남성", "여자": "여성", "여": "여성"})
        if "성별" in df.columns else pd.Series("", index=df.index, dtype="object")
    )
    age = (
        df["연령"].fillna("").map(clean_identifier_value).astype(str).str.strip()
        if "연령" in df.columns else pd.Series("", index=df.index, dtype="object")
    )
    age = age.replace({"nan": "", "None": ""})
    work["_target"] = (gender + " " + age).str.strip()
    target_col = first_col(df, ["타겟", "타겟명", "대상타겟"])
    if target_col:
        fallback_target = df[target_col].fillna("").astype(str).str.strip()
        work["_target"] = work["_target"].where(work["_target"].ne(""), fallback_target)
    work["_target"] = work["_target"].replace("", "미분류")
    work["_send"] = pd.to_numeric(df[send_col], errors="coerce").fillna(0)
    work["_click"] = pd.to_numeric(df[click_col], errors="coerce").fillna(0)
    work["_orders"] = (
        pd.to_numeric(df["주문건수"], errors="coerce").fillna(0)
        if "주문건수" in df.columns else 0
    )
    work["_products"] = (
        pd.to_numeric(df["상품수"], errors="coerce").fillna(0)
        if "상품수" in df.columns else 0
    )
    grouped = (
        work.groupby(["_date", "_time", "_channel", "_target"],
                     as_index=False, dropna=False, sort=True)
        .agg(_send=("_send", "sum"), _click=("_click", "sum"),
             _orders=("_orders", "sum"), _products=("_products", "max"))
        .sort_values(["_date", "_time", "_channel", "_target"], kind="stable")
    )
    weekday_ko = ("월", "화", "수", "목", "금", "토", "일")
    for _, row in grouped.iterrows():
        ts = pd.Timestamp(row["_date"]) if pd.notna(row["_date"]) else pd.NaT
        date_label = (
            f"{ts.month}/{ts.day}({weekday_ko[ts.weekday()]})" if pd.notna(ts) else "-"
        )
        time_label = str(row["_time"]).strip()
        if time_label:
            date_label += " " + time_label
        channel = str(row["_channel"])
        target = str(row["_target"])
        send = float(row["_send"])
        clicked = float(row["_click"])
        # CVR hover 상품수는 소재 시트의 "상품수"보다 실제 상품 편성 RAW를 우선합니다.
        # RCS 3개 캐러셀 운영인데 소재 시트에 MMS 기본값 4가 복사된 경우에는
        # RAW로 검증 불가능한 상황에서만 운영 기본 구성(3개)으로 보정합니다.
        source_products = int(round(float(row["_products"])))
        actual_products = _weekly_core_hover_actual_product_count(
            df, product_rows, row["_date"], str(row["_time"]), channel, target
        )
        products_count = (
            actual_products if actual_products is not None
            else 3 if channel == "RCS" and source_products == 4
            else source_products
        )
        detail = {
            "date": date_label,
            "target": target,
            "sent": f"{int(round(send)):,}",
            "clicked": f"{int(round(clicked)):,}",
            "ctr": f"{clicked / send * 100:.1f}%" if send > 0 else "-",
            "products": f"{products_count:,}",
            "orders": f"{int(round(float(row["_orders"]))):,}",
        }
        if channel in result:
            result[channel].append(detail)
        result["전체"].append({**detail, "target": f"{channel} · {target}"})
    return result


def _weekly_core_channel_hover_html(rows: list[dict], metric: str, channel: str) -> str:
    """주간 핵심실적 채널 KPI에 표시할 안전한 5열 표 형태 hover."""
    headers = (
        ["발송일", "타겟", "발송건수", "클릭수", "CTR"]
        if metric == "CTR" else ["발송일", "타겟", "상품수", "주문건수", "클릭수"]
    )
    fields = (
        ["date", "target", "sent", "clicked", "ctr"]
        if metric == "CTR" else ["date", "target", "products", "orders", "clicked"]
    )
    title = _html.escape(f"{channel} · 발송별 {'CTR' if metric == 'CTR' else '클릭 CVR'}")
    if not rows:
        return (
            f'<div class="weekly-channel-kpi-tooltip-title">{title}</div>'
            '<div class="weekly-channel-kpi-tooltip-empty">해당 유형의 발송 데이터가 없습니다.</div>'
        )
    head = "".join(
        f'<div class="weekly-channel-kpi-tooltip-cell weekly-channel-kpi-tooltip-head">{_html.escape(name)}</div>'
        for name in headers
    )
    cells = "".join(
        f'<div class="weekly-channel-kpi-tooltip-cell">{_html.escape(str(row.get(field, "-")))}</div>'
        for row in rows for field in fields
    )
    return (
        f'<div class="weekly-channel-kpi-tooltip-title">{title}</div>'
        f'<div class="weekly-channel-kpi-tooltip-table">{head}{cells}</div>'
    )


def _weekly_graph_aggregate(sw: pd.DataFrame) -> pd.DataFrame:
    """v1/v2 분할행을 같은 발송일·요일·시간대·발송유형 단위로 합산합니다."""
    if sw is None or sw.empty:
        return pd.DataFrame()

    d = sw.copy()
    d["_graph_date"] = pd.to_datetime(d.get("_date"), errors="coerce").dt.normalize()
    d["_graph_time"] = (
        d["시간대"].map(_v4482_time_key)
        if "시간대" in d.columns else ""
    )
    if "요일" in d.columns:
        d["_graph_weekday"] = d["요일"].fillna("").astype(str).str.strip()
    else:
        weekday_map = {0: "월", 1: "화", 2: "수", 3: "목", 4: "금", 5: "토", 6: "일"}
        d["_graph_weekday"] = d["_graph_date"].dt.dayofweek.map(weekday_map)
    d["_graph_channel"] = _weekly_kpi_channel_series(d)
    material_col = first_col(d, ["소재", "소재명"])
    d["_graph_material"] = (
        d[material_col].fillna("").astype(str).str.strip() if material_col else ""
    )

    send_col = first_col(d, ["발송 성공 건수", "총 발송 건수"])
    click_all_col = first_col(d, ["클릭 수", "클릭 수(uniq)"])
    click_uniq_col = first_col(d, ["클릭 수(uniq)", "클릭 수"])
    numeric_sources = {
        "_graph_send": send_col,
        "_graph_click_all": click_all_col,
        "_graph_click_uniq": click_uniq_col,
        "주문금액": "주문금액" if "주문금액" in d.columns else None,
        "주문수량": "주문수량" if "주문수량" in d.columns else None,
        "상품수": "상품수" if "상품수" in d.columns else None,
    }
    for target, source in numeric_sources.items():
        d[target] = (
            pd.to_numeric(d[source], errors="coerce").fillna(0)
            if source else 0.0
        )

    base_keys = ["_graph_date", "_graph_weekday", "_graph_time", "_graph_channel"]
    # 같은 소재의 v1/v2는 실적·클릭은 합산하고 상품수는 한 번만 반영합니다.
    by_material = d.groupby(base_keys + ["_graph_material"], as_index=False, dropna=False).agg(
        _graph_send=("_graph_send", "sum"),
        _graph_click_all=("_graph_click_all", "sum"),
        _graph_click_uniq=("_graph_click_uniq", "sum"),
        주문금액=("주문금액", "sum"),
        주문수량=("주문수량", "sum"),
        상품수=("상품수", "max"),
    )
    grouped = by_material.groupby(base_keys, as_index=False, dropna=False).agg(
        _graph_send=("_graph_send", "sum"),
        _graph_click_all=("_graph_click_all", "sum"),
        _graph_click_uniq=("_graph_click_uniq", "sum"),
        주문금액=("주문금액", "sum"),
        주문수량=("주문수량", "sum"),
        # 소재명이 다르거나 V1/V2의 상품수가 달라도 같은 날짜·시간대는 큰 값 한 번만 반영합니다.
        상품수=("상품수", "max"),
    )
    grouped["요일"] = grouped["_graph_weekday"]
    grouped["시간대"] = grouped["_graph_time"]
    grouped["_date"] = grouped["_graph_date"]
    grouped["클릭 수"] = grouped["_graph_click_all"]
    grouped["클릭 수(uniq)"] = grouped["_graph_click_uniq"]
    grouped["반응율"] = safe_div(grouped["_graph_click_all"], grouped["_graph_send"])
    grouped["반응율(uniq)"] = safe_div(grouped["_graph_click_uniq"], grouped["_graph_send"])
    grouped = grouped.sort_values(
        ["_graph_date", "_graph_time", "_graph_channel"], kind="stable"
    ).reset_index(drop=True)
    return grouped


def _send_run_key_series(df: pd.DataFrame) -> pd.Series:
    """모든 메뉴에서 공통으로 사용하는 실제 발송일·시간대 회차 키입니다.

    날짜 또는 시간대가 없는 예외 행은 서로 합치지 않아 임의 과소 집계를 막습니다.
    """
    if df is None or df.empty:
        return pd.Series(dtype="object")

    date_col = first_col(df, ["_date", "발송일", "발송일자", "일자", "날짜"])
    time_col = first_col(df, ["시간대", "_time", "발송시간", "시간"])
    dates = (
        pd.to_datetime(df[date_col], errors="coerce").dt.normalize()
        if date_col else pd.Series(pd.NaT, index=df.index)
    )
    times = (
        df[time_col].map(_v4482_time_key)
        if time_col else pd.Series("", index=df.index, dtype="object")
    )
    valid = dates.notna() & times.ne("")
    keys = pd.Series(index=df.index, dtype="object")
    keys.loc[valid] = dates.loc[valid].dt.strftime("%Y-%m-%d") + "|" + times.loc[valid]
    fallback_positions = pd.Series(range(len(df)), index=df.index).astype(str)
    keys.loc[~valid] = "ROW|" + fallback_positions.loc[~valid]
    return keys


def _unique_send_count(df: pd.DataFrame) -> int:
    """같은 실제 발송일·시간대를 1회로 계산합니다."""
    if df is None or df.empty:
        return 0
    return int(_send_run_key_series(df).nunique(dropna=True))


def _weekly_unique_send_count(sw: pd.DataFrame) -> int:
    """기존 주간 호출부 호환용 공통 발송횟수 계산 함수입니다."""
    return _unique_send_count(sw)


def _weekly_send_chart_labels(df: pd.DataFrame) -> list[str]:
    """합산 회차의 일자(요일)·시간대·발송유형 라벨을 만듭니다."""
    weekday_map = {0: "월", 1: "화", 2: "수", 3: "목", 4: "금", 5: "토", 6: "일"}
    labels = []
    for _, row in df.iterrows():
        date_value = pd.to_datetime(row.get("_date"), errors="coerce")
        if pd.notna(date_value):
            date_label = f"{date_value.day}({weekday_map.get(date_value.dayofweek, '')})"
        else:
            weekday = str(row.get("요일", "") or "").strip().replace("요일", "")
            date_label = weekday
        labels.append(
            f"{date_label}<br>{row.get('시간대','')}<br>{row.get('_graph_channel','MMS')}"
        )
    return labels


# 주간실적 「실적 추이 · 발송 현황」 발송 유형별 색상.
# 다른 대시보드 차트에 사용 중인 기본 블루·핑크에 맞춰 선명도를 통일하고,
# 병행 발송은 블루와 핑크가 섞인 보라 계열로 표시합니다.
_WEEKLY_SEND_MODE_COLORS = {
    "MMS 단독": "#2F6FEC",     # 대시보드 기본 블루
    "RCS 단독": "#EF4770",     # 기존 차트의 핑크
    "MMS+RCS 병행": "#9340D1",  # 블루 + 핑크 중간 계열 (퍼플)
}


def _weekly_graph_send_modes(grouped: pd.DataFrame) -> pd.Series:
    """주간 차트의 발송별 유형(단독/병행)을 결정하며 기존 집계값은 변경하지 않습니다."""
    if grouped is None or grouped.empty:
        return pd.Series(dtype="object")

    channels = grouped["_graph_channel"].fillna("").astype(str).str.upper().str.strip()
    modes = pd.Series("MMS 단독", index=grouped.index, dtype="object")
    modes.loc[channels.eq("RCS")] = "RCS 단독"
    modes.loc[channels.eq("MMS+RCS")] = "MMS+RCS 병행"

    dates = pd.to_datetime(grouped["_graph_date"], errors="coerce")
    times = grouped["_graph_time"].fillna("").astype(str).str.strip()
    # 날짜/시간이 없는 행끼리 우연히 묶여 병행으로 표시되지 않도록 제외합니다.
    valid = dates.notna() & times.ne("") & channels.isin(["MMS", "RCS"])
    if valid.any():
        matched = grouped.loc[valid, ["_graph_date", "_graph_time"]].copy()
        matched["_channel"] = channels.loc[valid]
        simultaneous = matched.groupby(
            ["_graph_date", "_graph_time"], dropna=False
        )["_channel"].transform(
            lambda ch: ch.eq("MMS").any() and ch.eq("RCS").any()
        )
        modes.loc[simultaneous.index[simultaneous]] = "MMS+RCS 병행"
    return modes


def _weekly_add_send_mode_legend(fig: go.Figure) -> None:
    """기존 데이터 시리즈는 유지하고 유형별 색상 범례만 추가합니다."""
    for mode, color in _WEEKLY_SEND_MODE_COLORS.items():
        fig.add_trace(
            go.Scatter(
                x=[None], y=[None], mode="markers",
                marker=dict(color=color, symbol="square", size=10),
                name=mode, showlegend=True, hoverinfo="skip",
            ),
            secondary_y=False,
        )


def _weekly_product_hover_for_send(send_row: pd.Series, pw: pd.DataFrame) -> str:
    """주간 MMS 상품실적 막대 hover에 해당 발송의 상품별 실적을 나열합니다."""
    if pw is None or pw.empty:
        return "상품 상세 없음"

    matched = pw.copy()

    # 상품 시트 발송일 + 시간대와 소재 시트 발송일 + 시간대를 정확히 연결합니다.
    send_date = pd.to_datetime(send_row.get("_date"), errors="coerce")
    if pd.notna(send_date) and "_date" in matched.columns:
        product_dates = pd.to_datetime(matched["_date"], errors="coerce").dt.normalize()
        matched = matched[product_dates.eq(pd.Timestamp(send_date).normalize())]

    send_time = _v4482_time_key(send_row.get("시간대", "")) if "_v4482_time_key" in globals() else str(send_row.get("시간대", "")).strip()
    if send_time and "시간대" in matched.columns:
        if "_v4482_time_key" in globals():
            time_keys = matched["시간대"].map(_v4482_time_key)
            matched = matched[time_keys.eq(send_time)]
        else:
            matched = matched[matched["시간대"].fillna("").astype(str).str.strip().eq(send_time)]

    material = str(send_row.get("소재", "") or "").strip()
    if material and material.lower() not in {"nan", "none", "nat"} and "소재" in matched.columns:
        material_match = matched[
            matched["소재"].fillna("").astype(str).str.strip().eq(material)
        ]
        if not material_match.empty:
            matched = material_match

    if matched.empty:
        return "상품 상세 없음"

    # 실제 발송 내 상품 순서 우선, 없으면 주문금액 내림차순
    sort_cols = []
    if "전시순서" in matched.columns:
        matched = matched.copy()
        matched["_hover_display_order"] = pd.to_numeric(matched["전시순서"], errors="coerce")
        sort_cols.append("_hover_display_order")
    if "주문금액" in matched.columns:
        if not sort_cols:
            matched = matched.copy()
        matched["_hover_amount"] = pd.to_numeric(matched["주문금액"], errors="coerce").fillna(0)
        sort_cols.append("_hover_amount")
    if sort_cols:
        ascending = [True if c == "_hover_display_order" else False for c in sort_cols]
        matched = matched.sort_values(sort_cols, ascending=ascending, na_position="last")

    lines = []
    for _, product_row in matched.iterrows():
        name = str(product_row.get("상품명", "") or "").strip() or "-"
        orders = pd.to_numeric(pd.Series([product_row.get("주문건수", 0)]), errors="coerce").fillna(0).iloc[0]
        qty = pd.to_numeric(pd.Series([product_row.get("주문수량", 0)]), errors="coerce").fillna(0).iloc[0]
        amount = pd.to_numeric(pd.Series([product_row.get("주문금액", 0)]), errors="coerce").fillna(0).iloc[0]
        lines.append(
            f"<b>{_html.escape(name)}</b><br>"
            f"주문건수 {int(round(float(orders))):,}건 · "
            f"주문수량 {int(round(float(qty))):,}개 · "
            f"주문금액 {int(round(float(amount))):,}원"
        )
    return "<br><br>".join(lines)


def weekly_product_chart(sw: pd.DataFrame, pw: pd.DataFrame | None = None) -> go.Figure:
    f = _weekly_graph_aggregate(sw)
    if pw is not None and not pw.empty and not f.empty:
        product_work = pw.copy()
        product_work["_send_run_key"] = _send_run_key_series(product_work)
        product_counts = product_work.groupby("_send_run_key", dropna=False).size()
        f["_send_run_key"] = _send_run_key_series(f)
        actual_counts = f["_send_run_key"].map(product_counts)
        f["상품수"] = actual_counts.fillna(f["상품수"])
    labels = _weekly_send_chart_labels(f)
    hover_details = [
        _weekly_product_hover_for_send(row, pw)
        for _, row in f.iterrows()
    ]
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    send_modes = _weekly_graph_send_modes(f)
    fig.add_trace(
        go.Bar(
            x=labels,
            y=f["주문금액"],
            name="주문금액",
            marker_color=[_WEEKLY_SEND_MODE_COLORS[mode] for mode in send_modes],
            text=[fmt_num(v) for v in f["주문금액"]],
            textposition="inside",
            customdata=hover_details,
            hovertemplate="%{customdata}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=labels, y=f["주문수량"], name="주문수량",
            mode="lines+markers+text",
            line=dict(color="#f4b000", width=3),
            text=[fmt_num(v) for v in f["주문수량"]],
            textposition="top center",
        ),
        secondary_y=True,
    )
    fig.add_trace(
        go.Scatter(
            x=labels, y=f["상품수"], name="상품수",
            mode="lines+markers+text",
            line=dict(color="#ed7d31", width=2),
            text=[fmt_num(v) for v in f["상품수"]],
            textposition="bottom center",
        ),
        secondary_y=True,
    )
    _weekly_add_send_mode_legend(fig)
    fig.update_yaxes(tickformat=",", gridcolor="#ddd", secondary_y=False)
    fig.update_yaxes(
        tickmode="linear",
        tick0=0,
        dtick=10,
        tickformat=",.0f",
        rangemode="tozero",
        showgrid=False,
        secondary_y=True,
    )
    fig.update_layout(
        title=dict(text="상품 실적", x=0.5, xanchor="center", font=dict(size=23)),
        height=560,
        margin=dict(l=60, r=70, t=70, b=150),
        plot_bgcolor="#ffffff",
        barmode="group",
        bargap=0.22,
        bargroupgap=0.08,
        xaxis=dict(
            automargin=True,
            tickfont=dict(size=10),
            categoryorder="array",
            categoryarray=labels,
        ),
        legend=dict(orientation="h", y=-.24, x=0.5, xanchor="center"),
    )
    return fig


def weekly_send_chart(sw: pd.DataFrame) -> go.Figure:
    """주간 발송 통계: 클릭수/CTR 모두 Uniq 기준, 발송별 상세 hover."""
    f = _weekly_graph_aggregate(sw)
    labels = _weekly_send_chart_labels(f)
    click_uniq = "클릭 수(uniq)"
    ctr_uniq = "반응율(uniq)"

    # 발송일·시간대·유형 단위로 통합된 값이므로 막대와 꺾은선에 동일한
    # hover를 사용합니다. CTR은 반드시 Uniq 클릭수/발송 성공 건수입니다.
    weekday_map = {0: "월", 1: "화", 2: "수", 3: "목", 4: "금", 5: "토", 6: "일"}
    hover_details = []
    for _, row in f.iterrows():
        date_value = pd.to_datetime(row.get("_date"), errors="coerce")
        if pd.notna(date_value):
            date_text = (
                f"{date_value.month}/{date_value.day}"
                f"({weekday_map[date_value.dayofweek]})"
            )
        else:
            date_text = str(row.get("요일", "") or "-").strip()
        time_text = _v4482_time_key(row.get("시간대", "")) or "-"
        channel = str(row.get("_graph_channel", "MMS") or "MMS")
        sent = float(row.get("_graph_send", 0) or 0)
        clicked = float(row.get("_graph_click_uniq", 0) or 0)
        ctr_text = f"{clicked / sent * 100:.1f}%" if sent > 0 else "-"
        hover_details.append(
            f"<b>{_html.escape(channel)}</b><br>"
            f"{_html.escape(date_text)} {_html.escape(time_text)}<br>"
            f"발송건수: {sent:,.0f}<br>"
            f"클릭수: {clicked:,.0f}<br>"
            f"CTR: {ctr_text}"
        )

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    send_modes = _weekly_graph_send_modes(f)
    fig.add_trace(
        go.Bar(
            x=labels, y=f[click_uniq], name="클릭 수(uniq)",
            marker_color=[_WEEKLY_SEND_MODE_COLORS[mode] for mode in send_modes],
            text=[fmt_num(v) for v in f[click_uniq]],
            textposition="inside",
            customdata=hover_details,
            hovertemplate="%{customdata}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=labels, y=f[ctr_uniq] * 100, name="CTR(Uniq)",
            mode="lines+markers+text",
            line=dict(color="#f4b000", width=3),
            text=[f"{float(v)*100:.1f}%" if pd.notna(v) else "-" for v in f[ctr_uniq]],
            textposition="top center",
            customdata=hover_details,
            hovertemplate="%{customdata}<extra></extra>",
        ),
        secondary_y=True,
    )
    _weekly_add_send_mode_legend(fig)
    fig.update_yaxes(tickformat=",", gridcolor="#ddd", secondary_y=False)
    fig.update_yaxes(
        tickmode="linear",
        tick0=0,
        dtick=1,
        tickformat=".1f",
        ticksuffix="%",
        rangemode="tozero",
        showgrid=False,
        secondary_y=True,
    )
    fig.update_layout(
        title=dict(text="발송 통계", x=0.5, xanchor="center", font=dict(size=23)),
        height=560,
        margin=dict(l=60, r=70, t=70, b=150),
        plot_bgcolor="#ffffff",
        barmode="group",
        bargap=0.22,
        bargroupgap=0.08,
        xaxis=dict(
            automargin=True,
            tickfont=dict(size=10),
            categoryorder="array",
            categoryarray=labels,
        ),
        legend=dict(orientation="h", y=-.24, x=0.5, xanchor="center"),
        hovermode="closest",
        hoverlabel=dict(
            bgcolor="#111827",
            bordercolor="#111827",
            font=dict(color="#ffffff", size=13),
            align="left",
        ),
    )
    return fig


def grouped_send_table(sw: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    send_col = first_col(sw, ["발송 성공 건수", "총 발송 건수"])
    click_col = first_col(sw, ["클릭 수(uniq)", "클릭 수"])
    work = sw.copy()
    work["_send_run_key"] = _send_run_key_series(work)
    g = work.groupby(keys, as_index=False).agg(
        발송횟수=("_send_run_key", "nunique"),
        발송건수=(send_col, "sum"),
        클릭수=(click_col, "sum"),
        주문건수=("주문건수", "sum"),
        주문금액=("주문금액", "sum"),
    )
    g["CTR(uniq)"] = safe_div(g["클릭수"], g["발송건수"])
    g["CVR(클릭>구매)"] = safe_div(g["주문건수"], g["클릭수"])
    g["객단가"] = safe_div(g["주문금액"], g["주문건수"])
    g["SPM"] = safe_div(g["주문금액"], g["발송건수"])
    g["발송당매출(발송횟수)"] = safe_div(g["주문금액"], g["발송횟수"])
    return g.fillna(0)


def _weekly_target_ctr_spm_cards(sw: pd.DataFrame, pw: pd.DataFrame | None = None) -> list[dict]:
    """선택 주차의 4개 성별·연령 타겟별 CTR/SPM 카드 값과 hover 상세를 반환합니다."""
    targets = [
        ("남성", "3040"),
        ("남성", "5060"),
        ("여성", "3040"),
        ("여성", "5060"),
    ]
    empty = [
        {
            "label": f"{gender} {age}",
            "ctr": None,
            "spm": None,
            "ctr_hover": [],
            "spm_hover": "상품별 주문금액\n데이터 없음",
        }
        for gender, age in targets
    ]
    if sw is None or sw.empty or not {"성별", "연령"}.issubset(sw.columns):
        return empty

    send_col = first_col(sw, ["발송 성공 건수", "총 발송 건수"])
    click_col = first_col(sw, ["클릭 수(uniq)", "클릭 수"])
    if send_col is None or click_col is None or "주문금액" not in sw.columns:
        return empty

    work = sw.copy()
    work["_weekly_target_gender"] = (
        work["성별"].fillna("").astype(str).str.strip()
        .replace({"남자": "남성", "남": "남성", "여자": "여성", "여": "여성"})
    )
    work["_weekly_target_age"] = work["연령"].map(clean_identifier_value)

    product_work = pw.copy() if isinstance(pw, pd.DataFrame) else pd.DataFrame()
    if not product_work.empty and {"성별", "연령"}.issubset(product_work.columns):
        product_work["_weekly_target_gender"] = (
            product_work["성별"].fillna("").astype(str).str.strip()
            .replace({"남자": "남성", "남": "남성", "여자": "여성", "여": "여성"})
        )
        product_work["_weekly_target_age"] = product_work["연령"].map(clean_identifier_value)

    result = []
    for gender, age in targets:
        target_rows = work[
            work["_weekly_target_gender"].eq(gender)
            & work["_weekly_target_age"].eq(age)
        ].copy()
        target_send = float(pd.to_numeric(target_rows[send_col], errors="coerce").fillna(0).sum())
        target_click = float(pd.to_numeric(target_rows[click_col], errors="coerce").fillna(0).sum())
        target_amount = float(pd.to_numeric(target_rows["주문금액"], errors="coerce").fillna(0).sum())

        # CTR hover: 소재 · 발송일 · 시간대 단위로 실제 발송건수/클릭수를 합산해 CTR을 표시합니다.
        material_col = first_col(target_rows, ["소재", "소재명"])
        ctr_rows = []
        if material_col and not target_rows.empty:
            material_detail = target_rows.copy()
            material_detail["_hover_material"] = (
                material_detail[material_col].fillna("").astype(str).str.strip()
                .replace({"": "소재명 없음", "nan": "소재명 없음", "None": "소재명 없음"})
            )
            if "_date" in material_detail.columns:
                material_detail["_hover_date"] = pd.to_datetime(
                    material_detail["_date"], errors="coerce"
                ).dt.strftime("%Y-%m-%d").fillna("-")
            else:
                date_col = first_col(material_detail, ["발송일", "날짜", "일자"])
                material_detail["_hover_date"] = (
                    parse_yyyymmdd_date(material_detail[date_col]).dt.strftime("%Y-%m-%d").fillna("-")
                    if date_col else "-"
                )
            time_col = first_col(material_detail, ["시간대", "발송시간", "시간"])
            material_detail["_hover_time"] = (
                material_detail[time_col].map(_v4482_time_key).fillna("").replace({"": "-"})
                if time_col else "-"
            )
            material_detail["_hover_send"] = pd.to_numeric(
                material_detail[send_col], errors="coerce"
            ).fillna(0)
            material_detail["_hover_click"] = pd.to_numeric(
                material_detail[click_col], errors="coerce"
            ).fillna(0)
            material_grouped = material_detail.groupby(
                ["_hover_material", "_hover_date", "_hover_time"],
                sort=False,
                as_index=False,
            ).agg(
                _hover_send=("_hover_send", "sum"),
                _hover_click=("_hover_click", "sum"),
            )
            for _, material_row in material_grouped.iterrows():
                material_send = float(material_row["_hover_send"] or 0)
                material_click = float(material_row["_hover_click"] or 0)
                material_ctr = material_click / material_send if material_send > 0 else 0
                ctr_rows.append({
                    "material": str(material_row["_hover_material"]),
                    "date": str(material_row["_hover_date"]),
                    "time": str(material_row["_hover_time"]),
                    "ctr": f"{material_ctr * 100:.1f}%",
                })

        # SPM hover: 해당 타겟으로 편성된 상품의 주문금액을 상품명별로 합산합니다.
        matched_products = pd.DataFrame()
        if not product_work.empty:
            if {"_weekly_target_gender", "_weekly_target_age"}.issubset(product_work.columns):
                matched_products = product_work[
                    product_work["_weekly_target_gender"].eq(gender)
                    & product_work["_weekly_target_age"].eq(age)
                ].copy()

            # 상품 시트에 타겟값이 없거나 직접 매칭 결과가 없으면 타겟 발송행의 일자·시간·소재로 연결합니다.
            if matched_products.empty and not target_rows.empty:
                matched_parts = []
                for _, target_send_row in target_rows.iterrows():
                    current_match = _weekly_send_carousel_match_products(target_send_row, product_work)
                    if not current_match.empty:
                        matched_parts.append(current_match)
                if matched_parts:
                    matched_products = pd.concat(matched_parts, axis=0)
                    matched_products = matched_products.loc[
                        ~matched_products.index.duplicated(keep="first")
                    ].copy()

        spm_lines = ["상품별 주문금액"]
        if not matched_products.empty and "상품명" in matched_products.columns:
            matched_products = matched_products.copy()
            matched_products["_hover_product_name"] = (
                matched_products["상품명"].fillna("").astype(str).str.strip()
                .replace({"": "상품명 없음", "nan": "상품명 없음", "None": "상품명 없음"})
            )
            product_amount_source = (
                matched_products["주문금액"]
                if "주문금액" in matched_products.columns
                else pd.Series(0, index=matched_products.index)
            )
            matched_products["_hover_product_amount"] = pd.to_numeric(
                product_amount_source, errors="coerce"
            ).fillna(0)
            product_grouped = (
                matched_products.groupby("_hover_product_name", as_index=False)["_hover_product_amount"]
                .sum()
                .sort_values("_hover_product_amount", ascending=False, kind="stable")
            )
            for _, product_row in product_grouped.iterrows():
                spm_lines.append(
                    f'{product_row["_hover_product_name"]} {int(round(float(product_row["_hover_product_amount"]))):,}원'
                )
        if len(spm_lines) == 1:
            spm_lines.append("데이터 없음")

        result.append({
            "label": f"{gender} {age}",
            "ctr": (target_click / target_send) if target_send > 0 else None,
            "spm": (target_amount / target_send) if target_send > 0 else None,
            "ctr_hover": ctr_rows,
            "spm_hover": "\n".join(spm_lines),
        })
    return result


def weekly_display_format(df: pd.DataFrame) -> pd.DataFrame:
    """주간 표 표시 형식을 안전하게 통일합니다."""
    out = df.copy()

    def format_percent_value(x):
        if pd.isna(x) or str(x).strip() in ["", "nan", "None"]:
            return ""
        if isinstance(x, str):
            value = x.strip()
            if value.endswith("%"):
                return value
            value = value.replace(",", "")
        else:
            value = x
        try:
            numeric = float(value)
            return fmt_pct(numeric)
        except (TypeError, ValueError):
            return str(x)

    def format_number_value(x):
        if pd.isna(x) or str(x).strip() in ["", "nan", "None"]:
            return ""
        if isinstance(x, str):
            value = x.strip()
            if value.endswith("%"):
                return value
            value = value.replace(",", "")
        else:
            value = x
        try:
            return fmt_num(float(value))
        except (TypeError, ValueError):
            return str(x)

    def format_spm_value(x):
        if pd.isna(x) or str(x).strip() in ["", "nan", "None"]:
            return ""
        if isinstance(x, str):
            value = x.strip().replace(",", "")
        else:
            value = x
        try:
            return f"{float(value):.1f}"
        except (TypeError, ValueError):
            return str(x)

    percent_cols = [
        "편성비중", "주문비중", "CTR(uniq)", "CVR(클릭>구매)",
        "CTR", "CVR"
    ]
    for c in percent_cols:
        if c in out.columns:
            out[c] = out[c].map(format_percent_value)

    if "SPM" in out.columns:
        out["SPM"] = out["SPM"].map(format_spm_value)

    number_cols = [
        "발송횟수", "상품수", "URL", "발송성공건수", "발송건수",
        "클릭수(uniq)", "클릭수", "객단가", "주문건수", "주문수량",
        "주문금액", "발송당매출(발송횟수)", "멤버십혜택가",
        "최저가", "가격차이", "전시순서"
    ]
    for c in number_cols:
        if c in out.columns:
            out[c] = out[c].map(format_number_value)

    return out.rename(columns={"발송당매출(발송횟수)": "1회 주문금액"})


def category_summary_table(
    pw: pd.DataFrame,
    category_col: str | None,
    week: str,
    year: int,
) -> pd.DataFrame:
    """편성비중·주문비중·주문금액과 총합계를 생성합니다."""
    # 대/중/소 카테고리 컬럼명이 원본마다 다를 수 있으므로
    # 요청한 카테고리 컬럼이 없으면 주간 화면이 중단되지 않도록 빈 표를 반환합니다.
    if not category_col or category_col not in pw.columns:
        return pd.DataFrame(columns=["연도", "주차", "행 레이블", "편성비중", "주문비중", "주문금액"])

    cat = (
        pw.groupby(category_col, dropna=False, as_index=False)
        .agg(
            편성수=("상품명", "size"),
            주문금액=("주문금액", "sum"),
        )
    )
    cat[category_col] = cat[category_col].fillna("미분류").astype(str)
    total_count = cat["편성수"].sum()
    total_amount = cat["주문금액"].sum()

    cat["편성비중"] = cat["편성수"] / total_count if total_count else 0
    cat["주문비중"] = cat["주문금액"] / total_amount if total_amount else 0

    # 주문비중 큰 순서
    cat = cat.sort_values(
        ["주문비중", "주문금액", category_col],
        ascending=[False, False, True],
    ).reset_index(drop=True)

    view = cat[[category_col, "편성비중", "주문비중", "주문금액"]].copy()
    view = view.rename(columns={category_col: "행 레이블"})
    view.insert(0, "주차", week)
    view.insert(0, "연도", year)

    total_row = pd.DataFrame([{
        "연도": "",
        "주차": "",
        "행 레이블": "총합계",
        "편성비중": 1.0 if total_count else 0,
        "주문비중": 1.0 if total_amount else 0,
        "주문금액": total_amount,
    }])
    return pd.concat([view, total_row], ignore_index=True)


def _weekly_black_plotly_text(fig: go.Figure) -> go.Figure:
    """주간실적 비-파이 그래프의 축/범례/수치/지도 라벨 글씨를 검정색으로 통일합니다."""
    out = go.Figure(fig)
    out.update_layout(font=dict(color="#000000"))
    try:
        out.update_xaxes(tickfont=dict(color="#000000"), title_font=dict(color="#000000"))
        out.update_yaxes(tickfont=dict(color="#000000"), title_font=dict(color="#000000"))
    except Exception:
        pass
    for trace in out.data:
        try:
            trace.textfont = dict(color="#000000")
        except Exception:
            pass
    try:
        if out.layout.legend is not None:
            out.layout.legend.font = dict(color="#000000")
    except Exception:
        pass
    try:
        for ann in out.layout.annotations or []:
            ann.font = dict(color="#000000")
    except Exception:
        pass
    return out


def _category_top_product_hover(
    pw: pd.DataFrame | None,
    category_col: str | None,
    top_n: int = 5,
) -> dict[str, str]:
    """카테고리별 주문금액 상위 상품을 hover용 문자열로 생성합니다."""
    if (
        pw is None
        or pw.empty
        or not category_col
        or category_col not in pw.columns
        or "상품명" not in pw.columns
        or "주문금액" not in pw.columns
    ):
        return {}

    _category_source_cols = [category_col, "상품명", "주문금액"]
    for _source_col in ["_date", "발송일", "시간대", "_time"]:
        if _source_col in pw.columns and _source_col not in _category_source_cols:
            _category_source_cols.append(_source_col)
    d = pw[_category_source_cols].copy()
    d[category_col] = d[category_col].fillna("미분류").astype(str)
    d["상품명"] = d["상품명"].fillna("상품명 없음").astype(str).str.strip()
    d.loc[d["상품명"].eq(""), "상품명"] = "상품명 없음"
    d["주문금액"] = pd.to_numeric(d["주문금액"], errors="coerce").fillna(0)
    d["_send_run_key"] = _send_run_key_series(d)

    product_stats = (
        d.groupby([category_col, "상품명"], as_index=False, dropna=False)
        .agg(
            발송횟수=("_send_run_key", "nunique"),
            주문금액=("주문금액", "sum"),
        )
        .sort_values(
            [category_col, "주문금액", "발송횟수", "상품명"],
            ascending=[True, False, False, True],
        )
    )

    hover_map: dict[str, str] = {}
    for category, group in product_stats.groupby(category_col, sort=False):
        top = group.head(max(int(top_n), 1))
        lines = []
        for rank, (_, row) in enumerate(top.iterrows(), start=1):
            # native Plotly hover가 파이 옆에 붙기 쉽도록 표시 폭만 줄입니다.
            compact_name = _weekly_short_display_name(str(row["상품명"]), max_len=20)
            # 상품명은 10자 단위로 최대 2줄까지만 노출
            first_line = compact_name[:10]
            second_line = compact_name[10:20]
            product_name = _html.escape(first_line)
            if second_line:
                product_name += "<br>&nbsp;&nbsp;&nbsp;" + _html.escape(second_line)
            send_count = int(row["발송횟수"])
            amount = float(row["주문금액"])
            lines.append(
                f"{rank}. {product_name}<br>&nbsp;&nbsp;&nbsp;{send_count}회 · {amount:,.0f}원"
            )
        hover_map[str(category)] = "<br>".join(lines)
    return hover_map


def category_pie_chart(
    table: pd.DataFrame,
    title: str,
    pw: pd.DataFrame | None = None,
    category_col: str | None = None,
) -> go.Figure:
    """주문비중 큰 순서부터 시계방향으로 표시하고 카테고리별 TOP5 상품을 hover에 노출합니다."""
    data = table[table["행 레이블"] != "총합계"].copy()
    data = data.sort_values(
        ["주문비중", "주문금액"],
        ascending=[False, False],
    ).reset_index(drop=True)

    # 음수 주문금액은 파이에서 표현할 수 없어 0으로 처리하되 표에는 원값 유지
    values = pd.to_numeric(data["주문금액"], errors="coerce").fillna(0).clip(lower=0)
    hover_map = _category_top_product_hover(pw, category_col, top_n=5)
    hover_top5 = data["행 레이블"].astype(str).map(hover_map).fillna("-")

    fig = go.Figure(
        go.Pie(
            labels=data["행 레이블"],
            values=values,
            customdata=hover_top5,
            sort=False,
            direction="clockwise",
            rotation=0,
            textinfo="label+percent",
            textposition="inside",
            hovertemplate=(
                "<b>%{label}</b><br>"
                "주문금액 %{value:,.0f}원<br>"
                "비중 %{percent}<br><br>"
                "<b>TOP5 상품</b><br>%{customdata}"
                "<extra></extra>"
            ),
        )
    )
    fig.update_layout(
        title=dict(text=title, x=0.5, xanchor="center"),
        height=560,
        # hover 박스가 파이 정중앙을 덮지 않고 좌/우 바깥쪽에 붙을 여유 확보
        margin=dict(l=70, r=70, t=70, b=40),
        hovermode="closest",
        hoverlabel=dict(
            align="left",
            bgcolor="rgba(255,255,255,0.98)",
            bordercolor="#cbd5e1",
            font=dict(size=11, color="#111827"),
        ),
        uniformtext_minsize=8,
        uniformtext_mode="show",
    )
    return fig


def clean_identifier_value(x):
    if pd.isna(x) or str(x).strip() in ["", "nan", "None"]:
        return ""
    value = str(x).strip().replace(",", "")
    if value.endswith(".0"):
        value = value[:-2]
    return value


def clean_identifier_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for c in ["연도", "월", "일", "일자", "연령", "SEG", "전시순서", "쇼라코드", "알파코드"]:
        if c in out.columns:
            out[c] = out[c].map(clean_identifier_value)
    return out


# ─────────────────────────────────────────────────────────────────────────────
# V1.9 데이터표 셀 드래그 합계/평균
# - Streamlit 1.49+ multi-cell 선택 사용
# - 숫자가 아닌 셀과 식별자 컬럼은 합산에서 제외
# - 여러 열 선택 시 단위가 섞이지 않도록 열별로 요약
# - 기존 행 선택 상세보기 표는 single-row + multi-cell 동시 지원
# ─────────────────────────────────────────────────────────────────────────────
_SELECTION_SUMMARY_EXCLUDED_COLUMNS = {
    "알파코드", "쇼라코드", "URL", "연도", "월", "일", "일자", "SEG", "전시순서"
}


def _streamlit_supports_multi_cell_selection() -> bool:
    """multi-cell 선택이 도입된 Streamlit 1.49 이상인지 확인한다."""
    version_text = str(getattr(st, "__version__", "0.0.0"))
    numbers = [int(x) for x in re.findall(r"\d+", version_text)[:3]]
    numbers += [0] * (3 - len(numbers))
    return tuple(numbers[:3]) >= (1, 49, 0)


def _selection_table_signature(df: pd.DataFrame | None) -> str:
    """선택 상태가 다른 표 데이터로 넘어가지 않도록 가벼운 표시 데이터 서명 생성."""
    if df is None or not isinstance(df, pd.DataFrame) or df.empty:
        return "empty"
    try:
        sample_idx = list(range(min(2, len(df))))
        if len(df) > 2:
            sample_idx += list(range(max(2, len(df) - 2), len(df)))
        sample = df.iloc[sorted(set(sample_idx))].copy()
        payload = "|".join(map(str, df.columns)) + f"|rows={len(df)}|" + sample.astype(str).to_csv(index=False)
        return hashlib.sha1(payload.encode("utf-8", errors="ignore")).hexdigest()[:10]
    except Exception:
        return f"rows{len(df)}_cols{len(df.columns)}"


def _parse_selection_numeric(value):
    """표시 셀 값을 합산 가능한 숫자로 변환. 반환값은 (숫자, 단위)."""
    if value is None or isinstance(value, bool) or pd.isna(value):
        return None, ""
    if isinstance(value, (int, float)):
        try:
            number = float(value)
            return (number, "") if math.isfinite(number) else (None, "")
        except Exception:
            return None, ""

    raw = str(value).strip()
    if not raw or raw.lower() in {"nan", "none", "null", "-", "—"}:
        return None, ""
    # 날짜·시간처럼 보이는 값은 숫자 합산에서 제외
    if re.fullmatch(r"\d{4}[-/.]\d{1,2}[-/.]\d{1,2}.*", raw) or re.fullmatch(r"\d{1,2}:\d{2}", raw):
        return None, ""

    unit = "%" if raw.endswith("%") else ""
    multiplier = 1.0
    compact_units = [
        ("천만원", 10_000_000.0),
        ("백만원", 1_000_000.0),
        ("만원", 10_000.0),
        ("천원", 1_000.0),
    ]
    for suffix, factor in compact_units:
        if suffix in raw:
            multiplier = factor
            raw = raw.replace(suffix, "")
            unit = "원"
            break

    cleaned = raw.replace(",", "").replace("₩", "").replace("원", "").replace("%", "").strip()
    cleaned = re.sub(r"\s*(회|건|개|명)$", "", cleaned)
    if not re.fullmatch(r"[-+]?\d+(?:\.\d+)?", cleaned):
        return None, ""
    try:
        return float(cleaned) * multiplier, unit
    except Exception:
        return None, ""


def _format_selection_summary_number(value: float, unit: str = "") -> str:
    try:
        number = float(value)
    except Exception:
        return str(value)
    if unit == "%":
        text = f"{number:,.2f}".rstrip("0").rstrip(".")
        return f"{text}%"
    if abs(number - round(number)) < 1e-9:
        text = f"{int(round(number)):,}"
    else:
        text = f"{number:,.2f}".rstrip("0").rstrip(".")
    return f"{text}{unit}"


def _render_selected_cell_summary(event, summary_df: pd.DataFrame | None) -> None:
    if event is None or summary_df is None or not isinstance(summary_df, pd.DataFrame) or summary_df.empty:
        return
    selection = getattr(event, "selection", None)
    if selection is None and isinstance(event, dict):
        selection = event.get("selection", {})
    cells = getattr(selection, "cells", None)
    if cells is None and isinstance(selection, dict):
        cells = selection.get("cells", [])
    cells = list(cells or [])
    if not cells:
        return

    by_column = {}
    numeric_count = 0
    for cell in cells:
        try:
            row_idx, col_name = cell[0], cell[1]
            row_idx = int(row_idx)
            col_name = str(col_name)
        except Exception:
            continue
        if col_name in _SELECTION_SUMMARY_EXCLUDED_COLUMNS:
            continue
        if col_name not in summary_df.columns or not (0 <= row_idx < len(summary_df)):
            continue
        value = summary_df.iloc[row_idx][col_name]
        # 중복 컬럼명 등 비정상 케이스는 합산 제외
        if isinstance(value, pd.Series):
            continue
        number, unit = _parse_selection_numeric(value)
        if number is None:
            continue
        bucket = by_column.setdefault(col_name, {"values": [], "units": []})
        bucket["values"].append(float(number))
        bucket["units"].append(unit)
        numeric_count += 1

    if numeric_count == 0:
        st.caption(f"선택 영역 · {len(cells):,}셀 · 합산 가능한 숫자 없음")
        return

    summaries = []
    for col_name in summary_df.columns:
        if col_name not in by_column:
            continue
        values = by_column[col_name]["values"]
        units = [u for u in by_column[col_name]["units"] if u]
        unit = units[0] if units and all(u == units[0] for u in units) else ""
        total = sum(values)
        avg = total / len(values) if values else 0
        summaries.append(
            f"{col_name} {len(values):,}셀 · 합계 {_format_selection_summary_number(total, unit)} · 평균 {_format_selection_summary_number(avg, unit)}"
        )

    if len(summaries) == 1:
        st.caption("선택 영역 · " + summaries[0])
    else:
        st.caption(f"선택 영역 · 숫자 {numeric_count:,}셀")
        for line in summaries:
            st.caption("• " + line)


def _weekly_black_dataframe_text(data):
    """주간실적 표의 셀/헤더 글씨를 검정색으로 통일합니다. 기존 배경색/행 강조는 유지합니다."""
    try:
        if isinstance(data, pd.DataFrame):
            styler = data.style
        elif hasattr(data, "set_properties") and hasattr(data, "data"):
            styler = data
        else:
            return data
        styler = styler.set_properties(**{"color": "#000000"})
        try:
            styler = styler.set_table_styles(
                [{"selector": "th", "props": [("color", "#000000")]}],
                overwrite=False,
            )
        except Exception:
            pass
        return styler
    except Exception:
        return data


_NUMERIC_SORT_EXCLUDED_COLUMNS = {
    "알파코드", "쇼라코드", "상품코드", "캠페인코드", "회원번호", "주문번호",
    "URL", "상품명", "소재", "문구", "타겟", "SEG", "상품 구분",
    "발송일", "발송일자", "일자", "날짜", "시간", "시간대", "요일",
}


def _sortable_number_cell(value):
    """표시용 숫자 문자열을 정렬 가능한 숫자와 표시 형식 정보로 분리합니다."""
    if value is None or isinstance(value, bool):
        return None
    try:
        missing = pd.isna(value)
        if isinstance(missing, bool) and missing:
            return None
    except Exception:
        return None
    if isinstance(value, numbers.Real):
        try:
            number = float(value)
            return (number, "", False, False, 0) if math.isfinite(number) else None
        except Exception:
            return None

    raw = str(value).strip()
    if not raw or raw.lower() in {"nan", "none", "null", "-", "—"}:
        return None
    if re.fullmatch(r"\d{4}[-/.]\d{1,2}(?:[-/.]\d{1,2})?.*", raw):
        return None
    if re.fullmatch(r"\d{1,2}:\d{2}(?::\d{2})?", raw):
        return None

    arrow = raw[:1] if raw[:1] in {"▲", "▼"} else ""
    if arrow:
        raw = raw[1:].strip()
    explicit_plus = raw.startswith("+")
    has_comma = "," in raw

    unit = ""
    for suffix in ["%p", "%", "천만원", "백만원", "만원", "천원", "주차", "원", "회", "건", "개", "명"]:
        if raw.endswith(suffix):
            unit = suffix
            raw = raw[:-len(suffix)].strip()
            break

    cleaned = raw.replace(",", "").replace("₩", "").strip()
    if not re.fullmatch(r"[-+]?\d+(?:\.\d+)?", cleaned):
        return None
    decimals = len(cleaned.split(".", 1)[1]) if "." in cleaned else 0
    try:
        number = float(cleaned)
    except Exception:
        return None
    if arrow == "▼":
        number = -abs(number)
    elif arrow == "▲":
        number = abs(number)
    return number, unit, bool(arrow), explicit_plus, min(decimals, 4)


def _numeric_sortable_dataframe(data):
    """문자열로 포맷된 숫자 열을 숫자형으로 복원해 전체 값 기준 정렬을 보장합니다.

    화면의 쉼표·단위·퍼센트 표시는 Styler로 유지하고, 식별자·날짜·혼합 문구 열은
    원문을 그대로 둡니다. 이미 Styler인 표는 기존 조건부 서식을 보존하기 위해 건드리지 않습니다.
    """
    if not isinstance(data, pd.DataFrame) or data.empty:
        return data

    view = data.copy()
    formatters = {}
    converted = False

    for column in view.columns:
        if str(column).strip() in _NUMERIC_SORT_EXCLUDED_COLUMNS:
            continue
        series = view[column]
        if pd.api.types.is_numeric_dtype(series):
            continue
        nonblank = series[~series.isna()].astype(str).str.strip()
        nonblank = nonblank[~nonblank.str.lower().isin({"", "nan", "none", "null", "-", "—"})]
        if len(nonblank) < 2:
            continue

        parsed_items = [_sortable_number_cell(value) for value in nonblank.tolist()]
        if any(item is None for item in parsed_items):
            continue
        units = {item[1] for item in parsed_items}
        arrow_flags = {item[2] for item in parsed_items}
        # 서로 다른 단위나 일반값/증감값이 섞인 열은 의미가 달라 자동 변환하지 않습니다.
        if len(units) != 1 or len(arrow_flags) != 1:
            continue

        parsed_full = series.map(
            lambda value: (_sortable_number_cell(value) or (float("nan"), "", False, False, 0))[0]
        )
        view[column] = pd.to_numeric(parsed_full, errors="coerce")
        converted = True

        unit = next(iter(units))
        use_arrow = next(iter(arrow_flags))
        use_plus = any(item[3] for item in parsed_items)
        decimals = max(item[4] for item in parsed_items)
        use_comma = any("," in str(value) for value in nonblank.tolist()) or unit in {
            "천만원", "백만원", "만원", "천원", "원", "회", "건", "개", "명"
        }

        def _formatter(value, *, _unit=unit, _arrow=use_arrow, _plus=use_plus,
                       _decimals=decimals, _comma=use_comma):
            if pd.isna(value):
                return "-"
            number = float(value)
            number_format = f",.{_decimals}f" if _comma else f".{_decimals}f"
            if _arrow:
                marker = "▲" if number > 0 else ("▼" if number < 0 else "-")
                return f"{marker} {format(abs(number), number_format)}{_unit}"
            sign = "+" if _plus and number > 0 else ""
            return f"{sign}{format(number, number_format)}{_unit}"

        formatters[column] = _formatter

    if not converted:
        return data
    return view.style.format(formatters, na_rep="-")


def selectable_dataframe(
    data,
    *,
    key: str,
    summary_df: pd.DataFrame | None = None,
    allow_row_selection: bool = False,
    row_selection_mode: str = "single-row",
    preserve_display_text: bool = False,
    **kwargs,
):
    """기존 st.dataframe 표시를 유지하면서 셀 드래그 합계/평균을 추가한다."""
    home_summary_rows = None
    if (
        str(key).startswith("home_")
        and isinstance(data, pd.DataFrame)
        and "구분" in data.columns
    ):
        summary_mask = data["구분"].astype(str).isin(["총합계", "증감"])
        if summary_mask.any():
            # 합계·증감은 한 행 안에서 숫자와 증감률 단위가 섞이므로 별도 표로 유지하고,
            # 상세 기간 행은 숫자형으로 전달해 헤더 정렬을 정확하게 처리합니다.
            home_summary_rows = data.loc[summary_mask].reset_index(drop=True)
            data = data.loc[~summary_mask].reset_index(drop=True)

    if summary_df is None:
        if isinstance(data, pd.DataFrame):
            summary_df = data
        else:
            # pandas Styler 등은 원본 DataFrame을 사용
            summary_df = getattr(data, "data", None)

    # 표시를 위해 문자열로 만든 숫자도 브라우저에서는 숫자 열로 전달해
    # 헤더 클릭 시 첫 글자가 아닌 전체 값 기준으로 정렬되게 합니다.
    # 단, 복사 시 표시 문자열(%, 쉼표 등)을 그대로 보존해야 하는 표는 원문 문자열을 유지합니다.
    if not preserve_display_text:
        data = _numeric_sortable_dataframe(data)

    # 주간실적 표는 배경/조건부 서식을 유지하면서 글씨와 숫자만 검정색으로 표시합니다.
    if str(key).startswith("weekly_"):
        data = _weekly_black_dataframe_text(data)

    if not _streamlit_supports_multi_cell_selection():
        if allow_row_selection:
            event = st.dataframe(
                data,
                key=key,
                on_select="rerun",
                selection_mode=row_selection_mode,
                **kwargs,
            )
        else:
            event = st.dataframe(data, **kwargs)
    else:
        widget_key = f"{key}_{_selection_table_signature(summary_df)}"
        modes = [row_selection_mode, "multi-cell"] if allow_row_selection else "multi-cell"
        event = st.dataframe(
            data,
            key=widget_key,
            on_select="rerun",
            selection_mode=modes,
            **kwargs,
        )
        _render_selected_cell_summary(event, summary_df)

    if home_summary_rows is not None and not home_summary_rows.empty:
        st.caption("총합계 · 직전 기간 대비 증감")
        st.dataframe(
            home_summary_rows,
            use_container_width=kwargs.get("use_container_width", True),
            hide_index=kwargs.get("hide_index", True),
            height=min(118, 38 + len(home_summary_rows) * 35),
        )
    return event

def render_weekly_product_grouped_table(
    raw_df: pd.DataFrame,
    formatted_df: pd.DataFrame,
    group_end_rows: set[int] | None = None,
    height: int = 680,
    total_labels: set[str] | None = None,
    total_bold_only: bool = False,
    apply_amount_colors: bool = True,
):
    # st.dataframe에서 border-*가 표시되지 않아 이 표만 실제 HTML table로 렌더링한다.
    # 추가 행/칸 없이 그룹 마지막 행 아래선만 2px로 강조한다.
    if formatted_df is None or formatted_df.empty:
        st.info("상품 실적 데이터가 없습니다.")
        return

    group_end_rows = set(group_end_rows or set())
    total_labels = set(total_labels or {"총합계"})
    cols = list(formatted_df.columns)
    numeric_cols = {
        "전시순서", "멤버십혜택가", "주문건수", "주문수량", "주문금액", "주문비중"
    }

    def _txt(value):
        if pd.isna(value):
            return ""
        return _html.escape(str(value), quote=True)

    header_html = "".join(f"<th>{_txt(c)}</th>" for c in cols)
    body_rows = []
    for pos in range(len(formatted_df)):
        frow = formatted_df.iloc[pos]
        rrow = raw_df.iloc[pos] if pos < len(raw_df) else frow
        row_texts = [_clean_text_value(v) for v in frow.tolist()]
        is_total = any(v in total_labels for v in row_texts)

        classes = []
        if pos in group_end_rows and not is_total:
            classes.append("group-end")
        if is_total:
            classes.append("total-row")

        amount = pd.to_numeric(pd.Series([rrow.get("주문금액", None)]), errors="coerce").iloc[0]
        bg = ""
        if apply_amount_colors and not is_total and pd.notna(amount):
            if float(amount) >= 3_000_000:
                bg = "background:#fff2cc;"
            elif float(amount) < 1_000_000:
                bg = "background:#e7e6e6;"

        cells = []
        for col_idx, col in enumerate(cols):
            display_value = frow.get(col, "")
            raw_value = rrow.get(col, "")
            data_num = ""
            if col in numeric_cols:
                raw_number_text = str(raw_value).replace(",", "").replace("%", "").strip()
                n = pd.to_numeric(pd.Series([raw_number_text]), errors="coerce").iloc[0]
                if pd.notna(n) and "%" in str(raw_value) and "비중" in col:
                    n = float(n) / 100
                if pd.notna(n):
                    data_num = f' data-num="{float(n)}"'
            cells.append(
                f'<td data-row="{pos}" data-col="{col_idx}" data-colname="{_txt(col)}"{data_num}>{_txt(display_value)}</td>'
            )
        cls = f' class="{" ".join(classes)}"' if classes else ""
        body_rows.append(f'<tr{cls} style="{bg}">{"".join(cells)}</tr>')

    viewport_height = max(360, int(height) - 42)
    total_row_css = (
        "font-weight:800;"
        if total_bold_only
        else "font-weight:800; background:#fff !important; border-top:2px solid #7c8797;"
    )
    html_doc = f"""<!doctype html>
<html lang='ko'>
<head>
<meta charset='utf-8'>
<style>
* {{ box-sizing:border-box; }}
html, body {{ margin:0; padding:0; background:#fff; font-family:'Pretendard','Noto Sans KR','Apple SD Gothic Neo',Arial,sans-serif; color:#111827; }}
.table-shell {{ width:100%; height:{height}px; display:flex; flex-direction:column; }}
.table-scroll {{ width:100%; height:{viewport_height}px; overflow:auto; border:1px solid #e4e8ef; border-radius:8px; background:#fff; }}
table {{ border-collapse:separate; border-spacing:0; min-width:100%; width:max-content; font-size:12px; line-height:1.35; }}
th, td {{ padding:8px 9px; white-space:nowrap; text-align:left; border-right:1px solid #e5e7eb; border-bottom:1px solid #e5e7eb; }}
th {{ position:sticky; top:0; z-index:4; background:#f5f8fc; font-weight:750; color:#111827; border-bottom:1px solid #d9dee7; }}
th:last-child, td:last-child {{ border-right:0; }}
tr.group-end td {{ border-bottom:2px solid #7c8797 !important; }}
tr.total-row td {{ {total_row_css} }}
td.cell-selected {{ outline:2px solid rgba(47,111,236,.62); outline-offset:-2px; background-image:linear-gradient(rgba(47,111,236,.08),rgba(47,111,236,.08)); }}
.summary {{ height:42px; display:flex; align-items:center; padding:0 10px; font-size:12px; color:#475569; overflow-x:auto; white-space:nowrap; }}
.summary strong {{ color:#111827; }}
</style>
</head>
<body>
<div class='table-shell'>
  <div class='table-scroll' id='tblwrap'>
    <table id='weeklyProductTable'>
      <thead><tr>{header_html}</tr></thead>
      <tbody>{''.join(body_rows)}</tbody>
    </table>
  </div>
  <div class='summary' id='summary'>셀을 드래그하면 선택한 숫자의 합계/평균을 볼 수 있습니다.</div>
</div>
<script>
(() => {{
  const table = document.getElementById('weeklyProductTable');
  const summary = document.getElementById('summary');
  let dragging = false, start = null, end = null;
  const cells = () => Array.from(table.querySelectorAll('tbody td'));
  function clearSel() {{ cells().forEach(c => c.classList.remove('cell-selected')); }}
  function applySel() {{
    clearSel();
    if (!start || !end) return;
    const r1=Math.min(start.r,end.r), r2=Math.max(start.r,end.r);
    const c1=Math.min(start.c,end.c), c2=Math.max(start.c,end.c);
    const selected=[];
    cells().forEach(td => {{
      const r=+td.dataset.row, c=+td.dataset.col;
      if (r>=r1 && r<=r2 && c>=c1 && c<=c2) {{ td.classList.add('cell-selected'); selected.push(td); }}
    }});
    const groups={{}};
    selected.forEach(td => {{
      if (td.dataset.num === undefined) return;
      const v=Number(td.dataset.num); if (!Number.isFinite(v)) return;
      const name=td.dataset.colname || '';
      (groups[name] ||= []).push(v);
    }});
    const parts=Object.entries(groups).map(([name, vals]) => {{
      const sum=vals.reduce((a,b)=>a+b,0), avg=sum/vals.length;
      const pct=name.includes('비중');
      const fmt=(x)=>pct ? (x*100).toFixed(1)+'%' : new Intl.NumberFormat('ko-KR',{{maximumFractionDigits:1}}).format(x);
      return `<strong>${{name}}</strong>&nbsp; ${{vals.length}}개 / 합계 ${{fmt(sum)}} / 평균 ${{fmt(avg)}}`;
    }});
    summary.innerHTML = parts.length ? parts.join('&nbsp;&nbsp;&nbsp;|&nbsp;&nbsp;&nbsp;') : `${{selected.length}}개 셀 선택`;
  }}
  table.addEventListener('mousedown', e => {{
    const td=e.target.closest('td'); if(!td) return;
    dragging=true; start={{r:+td.dataset.row,c:+td.dataset.col}}; end=start; e.preventDefault(); applySel();
  }});
  table.addEventListener('mouseover', e => {{
    if(!dragging) return; const td=e.target.closest('td'); if(!td) return;
    end={{r:+td.dataset.row,c:+td.dataset.col}}; applySel();
  }});
  window.addEventListener('mouseup', () => {{ dragging=false; }});
}})();
</script>
</body></html>"""
    components.html(html_doc, height=height, scrolling=False)


def weekly_delta(cur: float, prev: float, pp: bool = False) -> str:
    if pd.isna(cur) or pd.isna(prev):
        return "-"
    if pp:
        return change_label(cur - prev, pp=True)
    if prev == 0:
        return "-"
    return change_label((cur - prev) / abs(prev))


def weekly_delta_class(delta: str) -> str:
    """주간실적 카드 증감 색상: 상승 빨강 / 하락 파랑 / 동일·비교불가 검정."""
    text = str(delta or "").strip()
    if text.startswith("▲"):
        return "weekly-delta-up"
    if text.startswith("▼"):
        return "weekly-delta-down"
    return "weekly-delta-flat"


def build_weekly_detail_analysis(
    week: str,
    year: int,
    pw: pd.DataFrame,
    sw: pd.DataFrame,
    products_all: pd.DataFrame,
    sends_all: pd.DataFrame,
) -> str:
    """선택 주차의 실제 수치만 사용해 주간 분석 문구를 생성합니다."""
    # 상세 데이터도 선택 주차 종료일을 기준으로 과거 이력만 사용한다.
    # 미래 주차 데이터가 누적 횟수/평균/최고매출/상품 인사이트에 섞이지 않도록 cutoff 적용.
    _detail_week_end = pd.to_datetime(pw["_date"], errors="coerce").max() if "_date" in pw.columns and not pw.empty else pd.NaT

    products_history = products_all.copy()
    if not products_history.empty and pd.notna(_detail_week_end):
        _pdate_col = "_date" if "_date" in products_history.columns else first_col(products_history, ["발송일", "발송일자", "일자", "날짜"])
        if _pdate_col:
            _pdates = pd.to_datetime(products_history[_pdate_col], errors="coerce")
            products_history = products_history[_pdates.notna() & (_pdates <= _detail_week_end)].copy()

    sends_history = sends_all.copy()
    if not sends_history.empty and pd.notna(_detail_week_end):
        _sdate_col = "_date" if "_date" in sends_history.columns else first_col(sends_history, ["발송일시2", "발송일", "날짜", "일자"])
        if _sdate_col:
            _sdates = pd.to_datetime(sends_history[_sdate_col], errors="coerce")
            sends_history = sends_history[_sdates.notna() & (_sdates <= _detail_week_end)].copy()

    send_col = first_col(sw, ["발송 성공 건수", "총 발송 건수"])
    click_col = first_col(sw, ["클릭 수(uniq)", "클릭 수"])

    send_count = float(sw[send_col].sum())
    click_count = float(sw[click_col].sum())
    order_count = float(sw["주문건수"].sum())
    qty = float(sw["주문수량"].sum())
    amount = float(sw["주문금액"].sum())
    ctr = click_count / send_count if send_count else 0
    cvr = order_count / click_count if click_count else 0
    aov = amount / order_count if order_count else 0
    spm = amount / send_count if send_count else 0

    all_weeks = (
        sends_history[sends_history["_year"] == year]
        .groupby("주차")["_date"].min()
        .sort_values()
    )
    week_names = [str(x) for x in all_weeks.index]
    prev_sw = pd.DataFrame()
    if week in week_names and week_names.index(week) > 0:
        prev_week = week_names[week_names.index(week) - 1]
        prev_sw = sends_history[
            (sends_all["_year"] == year)
            & (sends_all["주차"].astype(str) == prev_week)
        ]

    send_runs = _unique_send_count(sw)
    prev_send_runs = _unique_send_count(prev_sw)
    product_count = int(len(pw)) if pw is not None else 0
    prev_product_count = int(len(prev_pw)) if prev_pw is not None else 0

    if not prev_sw.empty:
        psend = float(prev_sw[send_col].sum())
        pclick = float(prev_sw[click_col].sum())
        porders = float(prev_sw["주문건수"].sum())
        pqty = float(prev_sw["주문수량"].sum())
        pamount = float(prev_sw["주문금액"].sum())
        pctr = pclick / psend if psend else 0
        pcvr = porders / pclick if pclick else 0
        paov = pamount / porders if porders else 0
        pspm = pamount / psend if psend else 0
        prev_compare = (
            f"전주 대비 발송횟수 {weekly_delta(send_runs, prev_send_runs)} / "
            f"상품수 {product_count:,}건 {weekly_delta(product_count, prev_product_count)} / "
            f"발송건수 {weekly_delta(send_count, psend)} 운영\n"
            f"주문건수 {int(order_count):,}건 {weekly_delta(order_count, porders)} / "
            f"주문수량 {int(qty):,}건 {weekly_delta(qty, pqty)} / "
            f"주문금액 {compact_money(amount)} {weekly_delta(amount, pamount)} 기록\n"
            f"CTR {ctr*100:.1f}% {weekly_delta(ctr, pctr, pp=True)} / "
            f"CVR {cvr*100:.1f}% {weekly_delta(cvr, pcvr, pp=True)} / "
            f"객단가 {int(aov):,}원 {weekly_delta(aov, paov)} / "
            f"SPM {spm:.1f} {weekly_delta(spm, pspm)} 기록"
        )
    else:
        prev_compare = (
            f"발송횟수 {send_runs}회 / 상품수 {product_count}건 / 발송건수 {int(send_count):,}건 운영\n"
            f"주문건수 {int(order_count):,}건 / 주문수량 {int(qty):,}건 / "
            f"주문금액 {compact_money(amount)} 기록\n"
            f"CTR {ctr*100:.1f}% / CVR {cvr*100:.1f}% / "
            f"객단가 {int(aov):,}원 / SPM {spm:.1f} 기록"
        )

    product_rank = (
        pw.groupby("상품명", as_index=False)
        .agg(주문금액=("주문금액", "sum"))
        .sort_values("주문금액", ascending=False)
    )
    top = product_rank.head(1)
    over5 = product_rank[product_rank["주문금액"] >= 5_000_000]["상품명"].tolist()
    over3 = product_rank[
        (product_rank["주문금액"] >= 3_000_000)
        & (product_rank["주문금액"] < 5_000_000)
    ]["상품명"].tolist()
    under1 = product_rank[product_rank["주문금액"] < 1_000_000]["상품명"].tolist()

    top_line = ""
    if not top.empty:
        top_line = (
            f"[{top.iloc[0]['상품명']}] {compact_money(top.iloc[0]['주문금액'])}으로 "
            "금주 최고 매출 기록"
        )

    send_stats = sw.copy()
    send_stats["_SPM"] = safe_div(send_stats["주문금액"], send_stats[send_col])
    send_stats["_CTR"] = safe_div(send_stats[click_col], send_stats[send_col])
    max_spm = send_stats.loc[send_stats["_SPM"].idxmax()]
    max_ctr = send_stats.loc[send_stats["_CTR"].idxmax()]
    min_spm = send_stats.loc[send_stats["_SPM"].idxmin()]

    big_cat = pw.groupby("대카", as_index=False)["주문금액"].sum().sort_values("주문금액", ascending=False)
    mid_cat = pw.groupby("중카", as_index=False)["주문금액"].sum().sort_values("주문금액", ascending=False)
    big_total = big_cat["주문금액"].sum()
    big_lines = ", ".join(
        f"{r['대카']} {r['주문금액']/big_total*100:.1f}%"
        for _, r in big_cat.head(3).iterrows()
    )
    mid_lines = " > ".join(mid_cat.head(5)["중카"].astype(str).tolist())

    seg = grouped_send_table(sw, ["성별", "연령"])
    best_seg_spm = seg.loc[seg["SPM"].idxmax()]
    best_seg_amt = seg.loc[seg["주문금액"].idxmax()]

    weekday = grouped_send_table(sw, ["요일"])
    time_df = grouped_send_table(sw, ["시간대"])
    best_day = weekday.loc[weekday["SPM"].idxmax()]
    best_time = time_df.loc[time_df["SPM"].idxmax()]

    # 상품별 상세 인사이트는 동일 주차 동일 상품을 1개로 통합.
    # 원본 회차 집계는 유지하고, 대표행은 주간 최고 주문금액 회차를 사용하며 주간 다회 편성 성과를 앞에 요약.
    _weekly_product_groups = []
    for _pname, _pg in pw.groupby("상품명", sort=False):
        _pg = _pg.sort_values("주문금액", ascending=False)
        _weekly_total = float(pd.to_numeric(_pg["주문금액"], errors="coerce").fillna(0).sum())
        _weekly_product_groups.append((_pname, _weekly_total, _pg))
    _weekly_product_groups.sort(key=lambda x: x[1], reverse=True)

    _detail_lines = []
    for _pname, _weekly_total, _pg in _weekly_product_groups[:6]:
        _rep = _pg.iloc[0].copy()
        _base = make_insight(_rep, products_history)
        if len(_pg) >= 2:
            _vals = pd.to_numeric(_pg["주문금액"], errors="coerce").fillna(0).tolist()
            _seq = " → ".join(compact_money(v) for v in _vals)
            _all3 = all(v >= 3_000_000 for v in _vals)
            _all5 = all(v >= 5_000_000 for v in _vals)
            _status = "모두 500만원 이상 반복 고성과" if _all5 else ("모두 300만원 이상 안정 성과" if _all3 else "회차별 성과 편차 확인")
            _prefix = f"[{_pname}] 금주 총 {len(_pg)}회 편성, 회차별 주문금액 {_seq}·{_status}"
            if _base.startswith(f"[{_pname}] "):
                _base = _prefix + " > " + _base[len(f"[{_pname}] "):]
            else:
                _base = _prefix + " > " + _base
        _detail_lines.append(_base)
    product_insights = "\n".join(_detail_lines)

    price_df = merge_lowest_price(pw)
    unavailable = price_df[price_df["최저가 확보"] == "미확보"]["상품명"].dropna().astype(str).unique().tolist()
    price_line = (
        " " + " / ".join(unavailable)
        if unavailable else "발송일 최저가가 입력된 상품 중 미확보 사례 없음"
    )

    lines = [
        "■ 주간 요약",
        prev_compare,
        "",
        "■ MMS 상품 실적",
        top_line,
        ("[5백만원 이상] " + " / ".join(over5)) if over5 else "5백만원 이상 상품 없음",
        ("[3백만원 이상] " + " / ".join(over3)) if over3 else "3~5백만원 상품 없음",
        ("[1백만원 미만] " + " / ".join(under1)) if under1 else "1백만원 미만 상품 없음",
        "",
        "■ MMS 발송 통계",
        f"{max_spm.get('요일','')}({max_spm.get('시간대','')}) {max_spm.get('소재','')} "
        f"SPM {max_spm['_SPM']:.1f} 금주 최고 효율 기록",
        f"{max_ctr.get('요일','')}({max_ctr.get('시간대','')}) {max_ctr.get('소재','')} "
        f"CTR {max_ctr['_CTR']*100:.1f}% 금주 최고 반응 기록",
        f"{min_spm.get('요일','')}({min_spm.get('시간대','')}) {min_spm.get('소재','')} "
        f"SPM {min_spm['_SPM']:.1f} 금주 최저 효율 기록",
        "",
        "■ 카테고리 분석",
        f"대카테고리 기준 {big_lines} 매출 비중 차지",
        f"중카테고리 기준 {mid_lines} 중심 매출 구성",
        "",
        "■ SEG 분석",
        f"{best_seg_spm['성별']}{best_seg_spm['연령']} SPM {best_seg_spm['SPM']:.1f}로 최고 효율 기록",
        f"{best_seg_amt['성별']}{best_seg_amt['연령']} 주문금액 {compact_money(best_seg_amt['주문금액'])}으로 최고 매출 기여",
        "",
        "■ 요일·시간대 분석",
        f"{best_day['요일']}요일 SPM {best_day['SPM']:.1f}로 최고 효율 기록",
        f"{best_time['시간대']} 시간대 SPM {best_time['SPM']:.1f}로 시간대 최고 효율 기록",
        "",
        "■ 상품 인사이트",
        product_insights,
        "",
        "■ 최저가 미확보 상품",
        price_line,
    ]
    return "\n".join(str(x) for x in lines if x is not None)


def _weekly_plain_delta(cur: float, prev: float, pp: bool = False) -> str:
    if pd.isna(cur) or pd.isna(prev):
        return "-"
    if pp:
        diff = (cur - prev) * 100
        if abs(diff) < 0.05:
            diff = 0.0
        return f"{diff:+.1f}%p" if diff != 0 else "0.0%p"
    if prev == 0:
        return "-"
    diff = (cur - prev) / abs(prev) * 100
    if abs(diff) < 0.05:
        diff = 0.0
    return f"{diff:+.1f}%" if diff != 0 else "0.0%"


def _short_weekly_product_name(name: str) -> str:
    return _weekly_short_display_name(name)


def _weekly_product_insight_section_html(section_text: str) -> str:
    """상품별 상세 인사이트를 상품명 제목 + 하이픈 항목으로 표시합니다."""
    blocks = []
    for raw_line in str(section_text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue

        matched = re.match(r"^\[(.+?)\]\s*(.*)$", line)
        if not matched:
            blocks.append(
                f'<div style="margin:0 0 5px 0; line-height:1.55;">'
                f'{_html.escape(line)}</div>'
            )
            continue

        product_name = _html.escape(matched.group(1).strip())
        insight_text = matched.group(2).strip()
        insights = [
            part.strip().lstrip("-• ").strip()
            for part in re.split(r"\s+>\s+", insight_text)
            if part.strip()
        ]
        bullet_html = "".join(
            '<div style="margin:0 0 4px 12px; padding-left:10px; '
            'text-indent:-10px; line-height:1.55;">'
            f'- {_html.escape(insight)}</div>'
            for insight in insights
        )
        blocks.append(
            '<div style="margin:14px 0 12px 0;">'
            f'<div style="font-weight:800; margin-bottom:6px;">{product_name}</div>'
            f'{bullet_html}</div>'
        )

    return "".join(blocks)

def _extract_unit_count_from_name(name: str):
    """상품명에서 총 수량/매수 추출. 2+1, 3+3, 24롤×2팩, 본품+리필 등 복합 구성을 우선 해석."""
    s = str(name or "").replace("×", "x").replace("X", "x")

    # 1) 3+3, 2+1 등 합산형
    m = re.search(r"(\d+)\s*\+\s*(\d+)", s)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        total = a + b
        if 1 <= total <= 500:
            return total

    # 2) 24롤 x 2팩 / 12개 x 2박스
    m = re.search(r"(\d+)\s*(롤|개|매|봉|캔|팩)\s*x\s*(\d+)\s*(팩|박스|세트)?", s, re.I)
    if m:
        total = int(m.group(1)) * int(m.group(3))
        if 1 <= total <= 1000:
            return total

    # 3) 본품 + 리필 N개
    base = 0
    if re.search(r"본품", s):
        base = 1
    refill = re.search(r"리필[^0-9]{0,10}(\d+)\s*개", s)
    if refill:
        total = base + int(refill.group(1))
        if 1 <= total <= 500:
            return total

    # 4) 총 N개/매/봉 등 명시
    m = re.search(r"(?:총\s*)?(\d+)\s*(개|매|봉|캔|팩|롤|병|포|입)", s)
    if m:
        v = int(m.group(1))
        if 1 <= v <= 1000:
            return v

    # 5) 일반 패턴 중 최대값
    patterns = [
        r"(\d+)\s*매",
        r"(\d+)\s*개",
        r"(\d+)\s*봉",
        r"(\d+)\s*캔",
        r"(\d+)\s*팩",
        r"(\d+)\s*롤",
        r"(\d+)\s*병",
        r"(\d+)\s*포",
        r"(\d+)\s*입",
    ]
    vals = []
    for p in patterns:
        for mm in re.finditer(p, s):
            try:
                v = int(mm.group(1))
                if 1 <= v <= 1000:
                    vals.append(v)
            except Exception:
                pass
    return max(vals) if vals else None


def _unit_price_phrase(name: str, sale_price: float):
    cnt = _extract_unit_count_from_name(name)
    if not cnt or not sale_price or pd.isna(sale_price):
        return None
    unit = sale_price / cnt
    if "매" in str(name):
        label = "장당"
    else:
        label = "개당"
    return f"{label} {unit:,.0f}원"


def _weekly_product_history_stats(product_name: str, all_products: pd.DataFrame, week_end):
    h = all_products[all_products["상품명"].astype(str) == str(product_name)].copy()
    if h.empty:
        return None
    h["_date2"] = pd.to_datetime(h["_date"], errors="coerce")
    h = h[h["_date2"].notna() & (h["_date2"] <= week_end)]
    if h.empty:
        return None
    h = h.sort_values("_date2")
    amt = pd.to_numeric(h["주문금액"], errors="coerce").fillna(0)
    sale_col = first_col(h, ["멤버십 혜택가", "행사가", "판매가", "혜택가"])
    sale_vals = pd.to_numeric(h[sale_col], errors="coerce") if sale_col else pd.Series(dtype=float)
    return {
        "count": len(h),
        "avg": float(amt.mean()) if len(amt) else 0,
        "max": float(amt.max()) if len(amt) else 0,
        "ge3m": int((amt >= 3_000_000).sum()),
        "ge5m": int((amt >= 5_000_000).sum()),
        "last_date": h["_date2"].max(),
        "recent3": amt.tail(3).tolist(),
        "sale_last": float(sale_vals.iloc[-1]) if len(sale_vals) and pd.notna(sale_vals.iloc[-1]) else None,
        "sale_min": float(sale_vals.min()) if len(sale_vals) and sale_vals.notna().any() else None,
        "sale_max": float(sale_vals.max()) if len(sale_vals) and sale_vals.notna().any() else None,
    }


def _dominant_target_products(pw: pd.DataFrame, gender: str, age: str, topn: int = 3):
    sub = pw[
        (pw["성별"].astype(str) == str(gender))
        & (pw["연령"].astype(str).map(clean_identifier_value) == clean_identifier_value(age))
    ].copy()
    if sub.empty:
        return []
    g = sub.groupby("상품명", as_index=False)["주문금액"].sum().sort_values("주문금액", ascending=False)
    return [_short_weekly_product_name(x) for x in g.head(topn)["상품명"].astype(str)]


def _recent_4week_time_pattern(current_week: str, year: int, sends_all: pd.DataFrame):
    """최근 4주 요일/시간대 SPM 반복성. 3주 이상 동일 우위일 때만 인사이트 후보 반환."""
    send_col = first_col(sends_all, ["발송 성공 건수", "총 발송 건수"])
    if not send_col or sends_all.empty:
        return None

    wk_dates = (
        sends_all[sends_all["_year"] == year]
        .groupby("주차")["_date"].min()
        .sort_values()
    )
    weeks = [str(x) for x in wk_dates.index]
    if current_week not in weeks:
        return None
    idx = weeks.index(current_week)
    selected = weeks[max(0, idx-3):idx+1]
    if len(selected) < 3:
        return None

    time_winners = []
    day_winners = []
    for w in selected:
        sub = sends_all[(sends_all["_year"] == year) & (sends_all["주차"].astype(str) == w)].copy()
        if sub.empty:
            continue
        tg = grouped_send_table(sub, ["시간대"])
        dg = grouped_send_table(sub, ["요일"])
        if not tg.empty:
            time_winners.append(str(tg.loc[tg["SPM"].idxmax(), "시간대"]))
        if not dg.empty:
            day_winners.append(str(dg.loc[dg["SPM"].idxmax(), "요일"]))

    def winner_summary(vals):
        if not vals:
            return None
        vc = pd.Series(vals).value_counts()
        winner = str(vc.index[0])
        cnt = int(vc.iloc[0])
        return winner, cnt, len(vals)

    return {
        "time": winner_summary(time_winners),
        "day": winner_summary(day_winners),
        "weeks": selected,
    }


def _detect_current_product_status(product_name: str, all_products: pd.DataFrame):
    """최신 행의 상품명/상태성 컬럼에서 판매 가능성 확인. 불명확하면 None."""
    h = all_products[all_products["상품명"].astype(str) == str(product_name)].copy()
    if h.empty:
        return None
    h["_date2"] = pd.to_datetime(h["_date"], errors="coerce")
    h = h.sort_values("_date2")
    row = h.iloc[-1]

    status_cols = [c for c in ["상태","판매상태","상품상태","전시상태","재고상태"] if c in h.columns]
    raw = " ".join(str(row.get(c, "")) for c in status_cols)
    raw += " " + str(row.get("상품명",""))

    negative = ["판매중지","판매종료","품절","재고부족","전시종료","중단"]
    positive = ["판매중","판매가능","정상판매","재고있음"]

    if any(k in raw for k in negative):
        return False
    if any(k in raw for k in positive):
        return True
    return None


def _promotion_performance_stats(product_name: str, all_products: pd.DataFrame):
    """프로모션 컬럼이 있으면 일반/프로모션 평균 분리."""
    if "프로모션" not in all_products.columns:
        return None
    h = all_products[all_products["상품명"].astype(str) == str(product_name)].copy()
    if h.empty:
        return None
    h["주문금액"] = pd.to_numeric(h["주문금액"], errors="coerce").fillna(0)
    promo_mask = h["프로모션"].fillna("").astype(str).str.strip().replace("-", "").ne("")
    promo = h[promo_mask]
    normal = h[~promo_mask]
    if promo.empty or normal.empty:
        return None
    return {
        "promo_avg": float(promo["주문금액"].mean()),
        "normal_avg": float(normal["주문금액"].mean()),
        "promo_n": len(promo),
        "normal_n": len(normal),
    }


def _latest_and_high_perf_price(product_name: str, all_products: pd.DataFrame):
    """현재/최근 가격과 과거 고성과 운영 가격 비교."""
    h = all_products[all_products["상품명"].astype(str) == str(product_name)].copy()
    if h.empty:
        return None
    price_col = first_col(h, ["멤버십 혜택가","행사가","판매가","혜택가"])
    if not price_col:
        return None
    h["_date2"] = pd.to_datetime(h["_date"], errors="coerce")
    h["_price"] = pd.to_numeric(h[price_col], errors="coerce")
    h["_amt"] = pd.to_numeric(h["주문금액"], errors="coerce").fillna(0)
    h = h[h["_price"].notna()].sort_values("_date2")
    if h.empty:
        return None
    latest = h.iloc[-1]
    high = h[h["_amt"] >= 5_000_000]
    hp = float(high["_price"].mean()) if not high.empty else None
    return {
        "latest_price": float(latest["_price"]),
        "high_perf_avg_price": hp,
        "latest_date": latest["_date2"],
    }


def _product_target_strength_analysis(product_name: str, all_products: pd.DataFrame, week_end):
    """
    상품별 성별→연령→SEG 강세와 반복 운영 패턴을 실제 이력으로 판정.
    프로모션은 이 판정에 사용하지 않음.
    근거: 운영횟수, 주문금액, 평균매출, 300/500만원 이상 횟수, SPM(가능한 경우).
    """
    h = all_products[all_products["상품명"].astype(str) == str(product_name)].copy()
    if h.empty:
        return None

    h["_date2"] = pd.to_datetime(h["_date"], errors="coerce")
    h = h[h["_date2"].notna() & (h["_date2"] <= week_end)].sort_values("_date2")
    if len(h) < 2:
        return {"type": "insufficient", "count": len(h)}

    h["_amt"] = pd.to_numeric(h["주문금액"], errors="coerce").fillna(0)
    send_col = first_col(h, ["발송 성공 건수", "총 발송 건수", "발송건수"])
    if send_col:
        h["_send"] = pd.to_numeric(h[send_col], errors="coerce").fillna(0)
        h["_spm_calc"] = h["_amt"] / h["_send"].replace(0, pd.NA)
    elif "SPM" in h.columns:
        h["_spm_calc"] = pd.to_numeric(h["SPM"], errors="coerce")
    else:
        h["_spm_calc"] = pd.NA

    def stats(group_cols):
        g = h.groupby(group_cols, dropna=False).agg(
            운영횟수=("_amt","size"),
            평균매출=("_amt","mean"),
            최고매출=("_amt","max"),
            삼백이상=("_amt", lambda x: int((x >= 3_000_000).sum())),
            오백이상=("_amt", lambda x: int((x >= 5_000_000).sum())),
            평균SPM=("_spm_calc","mean"),
        ).reset_index()
        g["고성과율"] = g["오백이상"] / g["운영횟수"]
        return g

    gender = stats(["성별"]) if "성별" in h.columns else pd.DataFrame()
    age = stats(["성별","연령"]) if {"성별","연령"}.issubset(h.columns) else pd.DataFrame()
    seg = stats(["성별","연령","SEG"]) if {"성별","연령","SEG"}.issubset(h.columns) else pd.DataFrame()

    # 동일 타겟 반복 피로도: 최근 동일 성별/연령/SEG 3회 이상 연속 감소 + 최초 대비 30% 이상 감소
    fatigue = None
    if {"성별","연령","SEG"}.issubset(h.columns):
        for keys, sub in h.groupby(["성별","연령","SEG"], dropna=False):
            sub = sub.sort_values("_date2").tail(4)
            vals = sub["_amt"].tolist()
            if len(vals) >= 3:
                recent = vals[-3:]
                decreasing = all(recent[i] < recent[i-1] for i in range(1, len(recent)))
                drop = (recent[0] - recent[-1]) / recent[0] if recent[0] > 0 else 0
                if decreasing and drop >= 0.30:
                    fatigue = {
                        "target": keys, "vals": recent, "drop": drop,
                        "count": len(sub)
                    }
                    break

    # 안정 반복: 동일 성별/연령에서 최근 3회 이상 모두 300만원 이상, SEG 2개 이상이면 강한 근거
    stable = None
    if {"성별","연령"}.issubset(h.columns):
        for keys, sub in h.groupby(["성별","연령"], dropna=False):
            sub = sub.sort_values("_date2").tail(4)
            vals = sub["_amt"].tolist()
            seg_n = sub["SEG"].nunique(dropna=True) if "SEG" in sub.columns else 0
            if len(vals) >= 3 and all(v >= 3_000_000 for v in vals):
                stable = {"target": keys, "vals": vals, "seg_n": int(seg_n), "count": len(sub)}
                break

    # 성별 강세: 양쪽 2회 이상 + 평균매출 1.5배 이상 + SPM도 열위가 아니어야 강세 판정
    gender_strength = None
    if len(gender) >= 2:
        eligible = gender[gender["운영횟수"] >= 2].sort_values("평균매출", ascending=False)
        if len(eligible) >= 2:
            a, b = eligible.iloc[0], eligible.iloc[1]
            ratio = a["평균매출"] / b["평균매출"] if b["평균매출"] > 0 else float("inf")
            spm_ok = True
            if pd.notna(a["평균SPM"]) and pd.notna(b["평균SPM"]) and b["평균SPM"] > 0:
                spm_ok = a["평균SPM"] >= b["평균SPM"]
            if ratio >= 1.5 and spm_ok:
                gender_strength = (a, b, ratio)

    # 연령 강세: 같은 성별 안에서 3040/5060 등 2회 이상씩 비교
    age_strength = None
    if not age.empty:
        for gender_name, gg in age.groupby("성별"):
            eligible = gg[gg["운영횟수"] >= 2].sort_values("평균매출", ascending=False)
            if len(eligible) >= 2:
                a, b = eligible.iloc[0], eligible.iloc[1]
                ratio = a["평균매출"] / b["평균매출"] if b["평균매출"] > 0 else float("inf")
                spm_ok = True
                if pd.notna(a["평균SPM"]) and pd.notna(b["평균SPM"]) and b["평균SPM"] > 0:
                    spm_ok = a["평균SPM"] >= b["평균SPM"]
                if ratio >= 1.5 and spm_ok:
                    age_strength = (a, b, ratio)
                    break

    return {
        "type": "ok",
        "fatigue": fatigue,
        "stable": stable,
        "gender_strength": gender_strength,
        "age_strength": age_strength,
        "gender": gender,
        "age": age,
        "seg": seg,
    }


def _target_strength_sentence(product_name: str, analysis):
    # 분석 객체가 유효한 경우에만 생성. 결측 타겟은 각 분기에서 안전하게 제외.
    if not analysis or analysis.get("type") != "ok":
        return None
    short = _short_weekly_product_name(product_name)

    # 1순위: 동일 타겟 반복 하락
    f = analysis.get("fatigue")
    if f:
        g, a, seg = f["target"]
        vals = " → ".join(compact_money(v) for v in f["vals"])
        return (
            f"• {_with_topic(short)} 동일 타겟 {g}{clean_identifier_value(a)} {seg}에서 최근 3회 주문금액이 "
            f"{vals}으로 연속 하락해 최초 대비 {f['drop']*100:.0f}% 감소했습니다. "
            f"타겟 변경에 따른 차이가 아닌 동일 조건 반복 운영에서 성과 둔화가 확인된 만큼, "
            f"즉시 동일 SEG 재편성보다 최근 미발송 SEG로 전환 TEST하거나 일정 기간 미편성 후 재운영하는 것이 적절합니다."
        )

    # 2순위: 특정 성별/연령 강세
    ag = analysis.get("age_strength")
    if ag:
        a, b, ratio = ag
        spm_txt = ""
        if pd.notna(a["평균SPM"]) and pd.notna(b["평균SPM"]):
            spm_txt = f", 평균 SPM도 {a['평균SPM']:.1f} vs {b['평균SPM']:.1f}"
        return (
            f"• {_with_topic(short)} {a['성별']}{clean_identifier_value(a['연령'])}에서 {int(a['운영횟수'])}회 평균 "
            f"{compact_money(a['평균매출'])}, 500만원 이상 {int(a['오백이상'])}회를 기록한 반면 "
            f"{b['성별']}{clean_identifier_value(b['연령'])}은 {int(b['운영횟수'])}회 평균 {compact_money(b['평균매출'])}"
            f"{spm_txt}으로 차이가 확인. 평균매출이 {ratio:.1f}배 높은 {a['성별']}{clean_identifier_value(a['연령'])}을 "
            f"우선 편성하되, 해당 연령대 내 고성과 SEG와 미발송 SEG를 순차 TEST하는 것이 적절합니다."
        )

    gs = analysis.get("gender_strength")
    if gs:
        a, b, ratio = gs
        spm_txt = ""
        if pd.notna(a["평균SPM"]) and pd.notna(b["평균SPM"]):
            spm_txt = f", 평균 SPM {a['평균SPM']:.1f} vs {b['평균SPM']:.1f}"
        return (
            f"• {_with_topic(short)} {a['성별']} 타겟 {int(a['운영횟수'])}회 평균 {compact_money(a['평균매출'])}, "
            f"500만원 이상 {int(a['오백이상'])}회로 {b['성별']} 평균 {compact_money(b['평균매출'])} 대비 {ratio:.1f}배 높았고"
            f"{spm_txt}로 효율도 함께 확인. 단일 회차가 아닌 반복 이력에서 성별 강세가 확인된 만큼 "
            f"{a['성별']} 중심으로 편성하되 연령·SEG별 성과를 기준으로 세부 타겟을 좁히는 것이 적절합니다."
        )

    # 3순위: 안정적 반복 운영
    s = analysis.get("stable")
    if s:
        g, a = s["target"]
        vals = " → ".join(compact_money(v) for v in s["vals"])
        seg_text = f", {s['seg_n']}개 SEG에서 운영" if s["seg_n"] >= 2 else ""
        seg_part = f"·{s['seg_n']}개 SEG 운영" if s["seg_n"] >= 2 else ""
        return (
            f"• {_with_topic(short)} {g}{clean_identifier_value(a)} 최근 {len(s['vals'])}회 모두 300만원 이상{seg_part} > "
            f"동일 타겟 내 반복 성과 및 운영 안정성 확인, 고성과 SEG 순환과 미발송 SEG 확대 TEST 가능"
        )
    return None


def _next_week_action_candidates(pw, products_all, week_end):
    """근거가 충분한 차주 운영 제안 후보를 점수화. 타겟/가격/성과/미편성/카테고리 근거 사용."""
    actions=[]
    current=set(pw["상품명"].dropna().astype(str))
    current_keys={_weekly_normalize_product_key(x) for x in current if str(x).strip()}
    wk=pw.groupby("상품명",as_index=False).agg(주문금액=("주문금액","sum"),금주운영횟수=("상품명","size")).sort_values("주문금액",ascending=False)

    # 즉시 재편성 + 타겟 강세
    for _,r in wk[wk["주문금액"]>=5_000_000].head(5).iterrows():
        pname=str(r["상품명"]); hist=_weekly_product_history_stats(pname,products_all,week_end)
        if not hist: continue
        ta=_product_target_strength_analysis(pname,products_all,week_end)
        s=f"{_with_topic(_short_weekly_product_name(pname))} 금주 {compact_money(r['주문금액'])}, 누적 {hist['count']}회 운영 중 500만원 이상 {hist['ge5m']}회를 기록해 차주 재편성 우선 후보입니다."
        if ta and ta.get("age_strength"):
            a,b,ratio=ta["age_strength"]
            s+=f" {a['성별']}{clean_identifier_value(a['연령'])} 평균매출이 비교 연령대 대비 {ratio:.1f}배 높아 해당 타겟 내 고성과 SEG와 미발송 SEG를 순차 편성하는 것이 적절합니다."
        elif ta and ta.get("gender_strength"):
            a,b,ratio=ta["gender_strength"]
            s+=f" {a['성별']} 평균매출이 {b['성별']} 대비 {ratio:.1f}배 높아 {a['성별']} 중심 편성이 적절합니다."
        elif ta and ta.get("stable"):
            stable = ta["stable"]
            g, a = stable["target"]
            if stable.get("seg_n", 0) >= 2:
                s += (
                    f" {g}{clean_identifier_value(a)}에서 반복 성과가 유지되고 {stable['seg_n']}개 SEG 운영 이력이 확인돼 "
                    f"고성과 SEG 순환과 미발송 SEG 확대 TEST를 검토하는 것이 적절합니다."
                )
            else:
                s += (
                    f" {g}{clean_identifier_value(a)}에서 반복 성과가 유지돼 최근 고성과 조건을 우선 유지하되 "
                    f"동일 SEG 과다 반복은 피하고 미발송 SEG로 순차 확대 TEST하는 것이 적절합니다."
                )
        else:
            if int(hist.get("ge5m", 0)) >= 2:
                s += (
                    " 500만원 이상 반복 고성과 이력이 확인돼 최근 고성과 타겟·SEG 조건을 우선 유지하고 "
                    "미발송 SEG 확대 TEST를 검토하는 것이 적절합니다."
                )
            else:
                s += (
                    " 비교 가능한 타겟·SEG 근거가 충분하지 않아 최근 고성과 조건을 유지해 "
                    "1회 추가 편성 후 성과 재현 여부를 확인하는 것이 적절합니다."
                )
        actions.append((100+float(r["주문금액"])/1e6,"즉시 재편성",s))

    histdf=products_all.copy()
    histdf["_date2"]=pd.to_datetime(histdf["_date"],errors="coerce")

    # 가격 회복 시 재운영
    for pname,h in histdf.groupby("상품명"):
        pname=str(pname)
        if pname in current or _weekly_normalize_product_key(pname) in current_keys: continue
        h=h[h["_date2"].notna()&(h["_date2"]<=week_end)]
        amt=pd.to_numeric(h["주문금액"],errors="coerce").fillna(0)
        if len(h)<2 or (amt>=5_000_000).sum()<1: continue
        pi=_latest_and_high_perf_price(pname,products_all)
        if not pi or not pi["high_perf_avg_price"]: continue
        diff=(pi["latest_price"]-pi["high_perf_avg_price"])/pi["high_perf_avg_price"]*100
        if diff>=10:
            actions.append((70,"가격 조건",f"{_with_topic(_short_weekly_product_name(pname))} 과거 500만원 이상 고성과 이력이 있으나 최신 혜택가 {pi['latest_price']:,.0f}원으로 고성과 당시 평균 {pi['high_perf_avg_price']:,.0f}원 대비 {diff:.1f}% 높습니다. 현재 조건에서는 우선순위를 낮추고 과거 고성과 가격대에 근접할 경우 재운영을 검토하는 것이 적절합니다."))

    # 최근 미편성 고성과
    past=histdf[~histdf["상품명"].astype(str).isin(current)].copy()
    if not past.empty:
        dorm=past.groupby("상품명",as_index=False).agg(
            운영횟수=("상품명","size"),평균매출=("주문금액","mean"),최고매출=("주문금액","max"),
            최근발송일=("_date2","max"),고성과횟수=("주문금액",lambda x:int((pd.to_numeric(x,errors="coerce").fillna(0)>=5_000_000).sum())))
        dorm["미편성일수"]=(week_end.normalize()-dorm["최근발송일"].dt.normalize()).dt.days
        dorm=dorm[(dorm["운영횟수"]>=2)&(dorm["평균매출"]>=3_000_000)&(dorm["고성과횟수"]>=1)&dorm["미편성일수"].between(14,120)]
        for _,r in dorm.sort_values(["고성과횟수","평균매출"],ascending=False).head(5).iterrows():
            pname=str(r["상품명"])
            if _detect_current_product_status(pname,products_all) is False: continue
            pi=_latest_and_high_perf_price(pname,products_all)
            if pi and pi["high_perf_avg_price"]:
                diff=(pi["latest_price"]-pi["high_perf_avg_price"])/pi["high_perf_avg_price"]*100
                if diff>10: continue
            actions.append((80+r["고성과횟수"]*2,"최근 미편성",f"{_with_topic(_short_weekly_product_name(pname))} 과거 {int(r['운영횟수'])}회 중 {int(r['고성과횟수'])}회 500만원 이상, 평균 {compact_money(r['평균매출'])}을 기록했고 최근 {int(r['미편성일수'])}일간 미편성 상태입니다. 현재 판매 가능 여부와 최신 가격 조건을 확인한 뒤, 과거 고성과 당시와 유사한 조건이 유지되면 차주 재편성 후보로 검토하는 것이 적절합니다."))

    # 반복 부진 상품 → 상품 자체의 누적 성과를 직접 근거로 동일 카테고리 검증상품 교체
    # 카테고리 매출 비중은 교체의 직접 근거로 사용하지 않는다.
    for pname,h in products_all.groupby("상품명"):
        pname=str(pname)
        if pname not in current:
            continue
        hh=h[pd.to_datetime(h["_date"],errors="coerce")<=week_end]
        vals=pd.to_numeric(hh["주문금액"],errors="coerce").fillna(0)
        if len(vals) < 2:
            continue
        ge3 = int((vals>=3_000_000).sum())
        if ge3 == 0:
            wkrow=pw[pw["상품명"].astype(str)==pname]
            if wkrow.empty:
                continue
            catname=str(wkrow["대카"].iloc[0]).strip()
            short_name=_short_weekly_product_name(pname)
            amount_history = " / ".join(compact_money(v) for v in vals.tolist())
            actions.append((
                65,
                "상품 교체",
                f"{_with_topic(short_name)}({amount_history}) 등 반복 운영 대비 성과가 제한적인 상품은 "
                f"편성 우선순위를 조정하고 동일 카테고리 내 검증 상품으로 교체 검토"
            ))

    seen=set(); out=[]
    for score,kind,s in sorted(actions,key=lambda x:x[0],reverse=True):
        if s in seen: continue
        seen.add(s); out.append((score,kind,s))
    return out


def _season_gap_action(pw, products_all, week_end):
    """최근 4주 시즌 상품군별 실제 편성 횟수 차이가 클 때만 공백 제안."""
    start=week_end-pd.Timedelta(days=27)
    d=pd.to_datetime(products_all["_date"],errors="coerce")
    recent=products_all[(d>=start)&(d<=week_end)].copy()
    if int(week_end.month) not in [6,7,8]: return None
    groups={"냉방가전":r"선풍기|써큘|서큘|에어컨|냉풍","여행용품":r"캐리어|여행|파우치|보스턴백","선케어":r"선크림|선스틱|선쿠션|자외선","냉감·기능성 의류":r"냉감|쿨링|드라이셀|기능성|언더셔츠"}
    names=recent["상품명"].fillna("").astype(str)
    counts={k:int(names.str.contains(p,case=False,regex=True).sum()) for k,p in groups.items()}
    mx=max(counts,key=counts.get); mn=min(counts,key=counts.get)
    if counts[mx]>=max(3,counts[mn]*2+1):
        detail=" / ".join(f"{k} {v}회" for k,v in counts.items())
        return f"최근 4주 시즌 상품 편성은 {detail}로 구성됐습니다. {mx} 편성이 상대적으로 많은 반면 {mn} 편성이 적어, 동일 상품군 반복 확대보다 {mn} 신규·유사신규 상품 TEST를 우선 검토해 시즌 매출원을 분산할 필요가 있습니다."
    return None


def _seasonal_last_year_evidence(products_all: pd.DataFrame, week_end):
    """
    시즌성 근거 탐색 우선순위:
    1) 전년 동일시점 ±35일
    2) 전년 동일 시즌 월(기준월 ±1개월)
    3) 보유 데이터 전체 과거 동일 시즌 월
    상품명 + 대카 + 중카를 함께 탐지하며 실제 300만원 이상 이력이 있는 상품만 반환.
    """
    if pd.isna(week_end):
        return []

    df = products_all.copy()
    df["_date2"] = pd.to_datetime(df["_date"], errors="coerce")
    df = df[df["_date2"].notna() & (df["_date2"] < week_end)].copy()
    if df.empty:
        return []

    price_col = first_col(df, ["멤버십 혜택가", "멤버십혜택가", "혜택가", "최종혜택가", "행사가", "판매가", "MMS혜택가", "MMS 혜택가", "실판매가"])
    df["_amt"] = pd.to_numeric(df["주문금액"], errors="coerce").fillna(0)
    df["_price"] = pd.to_numeric(df[price_col], errors="coerce") if price_col else pd.NA

    prior_year = int(week_end.year) - 1
    exact_start = (week_end - pd.DateOffset(years=1) - pd.Timedelta(days=35)).normalize()
    exact_end = (week_end - pd.DateOffset(years=1) + pd.Timedelta(days=35)).normalize()

    season_months = {
        1:[12,1,2], 2:[1,2,3], 3:[2,3,4], 4:[3,4,5],
        5:[4,5,6], 6:[5,6,7], 7:[6,7,8], 8:[7,8,9],
        9:[8,9,10], 10:[9,10,11], 11:[10,11,12], 12:[11,12,1]
    }[int(week_end.month)]

    scopes = [
        ("전년 동시점", df[df["_date2"].between(exact_start, exact_end)].copy()),
        ("전년 동시즌", df[(df["_date2"].dt.year == prior_year) & (df["_date2"].dt.month.isin(season_months))].copy()),
        ("과거 동시즌", df[(df["_date2"].dt.year < int(week_end.year)) & (df["_date2"].dt.month.isin(season_months))].copy()),
    ]

    labels = pd.Series([""] * len(df), index=df.index)
    if "대카" in df.columns:
        labels = labels + " " + df["대카"].fillna("").astype(str)
    if "중카" in df.columns:
        labels = labels + " " + df["중카"].fillna("").astype(str)

    patterns = _season_keyword_match_mask(df["상품명"], labels)

    for scope_name, scope_df in scopes:
        if scope_df.empty:
            continue
        scope_labels = pd.Series([""] * len(scope_df), index=scope_df.index)
        if "대카" in scope_df.columns:
            scope_labels = scope_labels + " " + scope_df["대카"].fillna("").astype(str)
        if "중카" in scope_df.columns:
            scope_labels = scope_labels + " " + scope_df["중카"].fillna("").astype(str)

        combined = scope_df["상품명"].fillna("").astype(str) + " " + scope_labels
        results = []

        for group_name, pat_kw in patterns.items():
            sub = scope_df[combined.str.contains(pat_kw, case=False, regex=True, na=False)].copy()
            if sub.empty:
                continue

            for pname, h in sub.groupby("상품명"):
                h = h.sort_values("_date2")
                n = len(h)
                avg_amt = float(h["_amt"].mean())
                max_amt = float(h["_amt"].max())
                ge3 = int((h["_amt"] >= 3_000_000).sum())
                ge5 = int((h["_amt"] >= 5_000_000).sum())
                if ge3 < 1:
                    continue

                avg_price = float(h["_price"].mean()) if pd.to_numeric(h["_price"], errors="coerce").notna().any() else None
                hp3 = h[h["_amt"] >= 3_000_000]
                hp5 = h[h["_amt"] >= 5_000_000]
                hp3_price = float(pd.to_numeric(hp3["_price"], errors="coerce").mean()) if not hp3.empty and pd.to_numeric(hp3["_price"], errors="coerce").notna().any() else None
                hp5_price = float(pd.to_numeric(hp5["_price"], errors="coerce").mean()) if not hp5.empty and pd.to_numeric(hp5["_price"], errors="coerce").notna().any() else None

                target_cols = [c for c in ["성별","연령","SEG"] if c in h.columns]
                target_text = ""
                target_amt = None
                if target_cols:
                    tg = (
                        h.groupby(target_cols, dropna=False)["_amt"]
                        .mean()
                        .reset_index()
                        .sort_values("_amt", ascending=False)
                    )
                    if not tg.empty:
                        r0 = tg.iloc[0]
                        bits = []
                        if "성별" in target_cols:
                            v = _clean_text_value(r0["성별"])
                            if v: bits.append(v)
                        if "연령" in target_cols:
                            v = _clean_text_value(clean_identifier_value(r0["연령"]))
                            if v: bits.append(v)
                        if "SEG" in target_cols:
                            v = _clean_text_value(r0["SEG"])
                            if v: bits.append(v)
                        target_text = " ".join(bits)
                        target_amt = float(r0["_amt"])

                _best_row = h.sort_values("_amt", ascending=False).iloc[0]
                _best_date = _best_row.get("_date2", pd.NaT)
                _best_price = pd.to_numeric(pd.Series([_best_row.get("_price", pd.NA)]), errors="coerce").iloc[0]

                results.append({
                    "scope": scope_name,
                    "group": group_name,
                    "product": str(pname),
                    "count": n,
                    "avg_amt": avg_amt,
                    "max_amt": max_amt,
                    "ge3": ge3,
                    "ge5": ge5,
                    "avg_price": avg_price,
                    "hp3_price": hp3_price,
                    "hp5_price": hp5_price,
                    "target": target_text,
                    "target_avg": target_amt,
                    "best_date": _best_date,
                    "best_price": float(_best_price) if pd.notna(_best_price) else None,
                })

        if results:
            return sorted(results, key=lambda x: (x["ge5"], x["ge3"], x["avg_amt"]), reverse=True)

    return []


def _normalize_season_group(product_name: str, current_group: str) -> str:
    """상품명 기반 시즌 상품군 보정. 명확한 상품 키워드를 일반 키워드보다 우선."""
    name = _clean_text_value(product_name).lower()
    if any(k in name for k in ["우양산", "양산", "우산"]):
        return "우양산"
    if any(k in name for k in ["캐리어", "여행가방", "트렁크"]):
        return "캐리어·여행용품"
    if any(k in name for k in ["선스틱", "선크림", "선쿠션", "자외선"]):
        return "선케어"
    if any(k in name for k in ["냉감", "쿨링", "드라이셀", "흡습속건"]):
        return "냉감·기능성 의류"
    if any(k in name for k in ["선풍기", "서큘", "써큘", "에어써큘", "냉풍기"]):
        return "냉방가전"
    return current_group

def _season_specific_action(group_name: str) -> str:
    actions = {
        "우양산": "1만원 내외 가격대의 경량·휴대용·암막 기능을 갖춘 우양산",
        "캐리어·여행용품": "휴가·여행 수요가 명확한 동시즌 여행·레저 상품",
        "여행용 소형가전": "휴대성·소형·멀티전압 등 여행 편의성이 명확한 소형가전",
        "선케어": "휴대성·간편 도포·높은 자외선 차단 지수를 갖춘 선스틱·선쿠션·선크림",
        "냉감·기능성 의류": "냉감·흡습속건·통기성 기능이 명확한 여름 기능성 의류",
        "냉방가전": "리모컨·저소음·공기순환·공간효율 등 사용 편의성이 강화된 선풍기·서큘레이터",
        "보양식·간편식": "간편 조리·대중성·가격 경쟁력이 검증된 동시즌 간편식",
    }
    return actions.get(group_name, "동일 시즌 수요와 기능성이 명확한 상품")


def _marketing_calendar_reason(group_name: str, ref_date=None) -> str:
    """월별/계절 마케팅 캘린더 기반 '왜 지금인가' 근거."""
    try:
        _ref = pd.to_datetime(ref_date, errors="coerce")
        month = int(_ref.month) if pd.notna(_ref) else None
    except Exception:
        month = None
    if month is None:
        return ""

    reasons = {
        1: {
            "default": "신년·설 준비 수요가 확대되는 01월",
            "건강": "신년 건강관리와 설 선물 수요가 함께 확대되는 01월",
        },
        2: {"default": "설 이후 신학기·봄 준비 수요가 시작되는 02월"},
        3: {"default": "신학기·입학·이사와 봄맞이 수요가 집중되는 03월"},
        4: {"default": "환절기·봄나들이·야외활동 수요가 확대되는 04월"},
        5: {"default": "가정의달 선물·나들이 수요가 집중되는 05월"},
        6: {
            "default": "초여름·장마 준비와 휴가 사전 수요가 시작되는 06월",
            "우양산": "장마 시작과 자외선 차단 수요가 함께 커지는 06월",
            "냉방가전": "기온 상승으로 냉방가전 수요가 본격화되는 06월",
        },
        7: {
            "default": "장마·폭염·여름휴가 수요가 동시에 집중되는 07월",
            "우양산": "장마·폭염이 겹쳐 우천 대응과 자외선 차단 수요가 동시에 커지는 07월",
            "냉방가전": "폭염·열대야로 냉방가전 수요가 집중되는 07월",
            "캐리어·여행용품": "본격적인 여름휴가·여행 수요가 확대되는 07월",
            "선케어": "휴가·야외활동과 강한 자외선으로 선케어 수요가 집중되는 07월",
            "냉감·기능성 의류": "폭염과 야외활동 증가로 냉감·흡습속건 의류 수요가 커지는 07월",
            "보양식·간편식": "초복·중복 등 보양식 수요가 집중되는 07월",
        },
        8: {"default": "폭염·휴가 후반과 개학 준비 수요가 이어지는 08월"},
        9: {"default": "추석 선물·귀성 및 환절기 수요가 확대되는 09월"},
        10: {"default": "가을 나들이·환절기·겨울 준비 수요가 시작되는 10월"},
        11: {"default": "겨울 준비·김장·연말 쇼핑 수요가 확대되는 11월"},
        12: {"default": "한파·크리스마스·연말 선물 수요가 집중되는 12월"},
    }
    month_map = reasons.get(month, {})
    return month_map.get(group_name) or month_map.get("default") or f"{month:02d}월 시즌 수요가 형성되는 시기"


def _season_single_or_repeat_sentence(x: dict) -> str:
    name = _safe_product_label(x["product"])
    subject = _with_topic(name)
    scope = x["scope"]
    price_bits = []
    if int(x.get("count", 0)) == 1:
        one_price = x.get("avg_price")
        if one_price is None:
            one_price = x.get("hp5_price") if x.get("hp5_price") is not None else x.get("hp3_price")
        if one_price is not None:
            price_bits.append(f"당시 혜택가 {one_price:,.0f}원")
    else:
        if x.get("avg_price") is not None:
            label = "전년 평균 혜택가" if scope.startswith("전년") else "과거 시즌 평균 혜택가"
            price_bits.append(f"{label} {x['avg_price']:,.0f}원")
        if x.get("hp5_price") is not None:
            price_bits.append(f"500만원 이상 고성과 회차 평균 혜택가 {x['hp5_price']:,.0f}원")
        elif x.get("hp3_price") is not None:
            price_bits.append(f"300만원 이상 고성과 회차 평균 혜택가 {x['hp3_price']:,.0f}원")

    target = _clean_text_value(x.get("target"))
    target_part = ""
    if target:
        target_part = f", 주요 고성과 타겟 {target}"
        if x.get("target_avg") is not None:
            target_part += f" 평균 {compact_money(x['target_avg'])}"

    price_part = f", {', '.join(price_bits)}" if price_bits else ""
    season_group = _normalize_season_group(x["product"], x["group"])
    action_product = _season_specific_action(season_group)
    calendar_reason = _marketing_calendar_reason(season_group, x.get("ref_date"))

    if int(x["count"]) == 1:
        # 1회 성과는 '검증'이 아니라 '고성과 사례'로만 표현
        return (
            f"{subject} {scope} 1회 운영에서 {compact_money(x['max_amt'])}을 기록한 고성과 사례이며{price_part}"
            f"{target_part}. 단일 운영 사례인 만큼 반복 성과가 검증된 상품으로 단정할 수는 없으나, "
            f"{calendar_reason} 시즌 수요와 과거 고성과가 함께 확인된 만큼 당시와 유사한 가격 조건을 확보한 "
            f"{action_product}의 신규·유사신규 TEST를 검토할 필요가 있습니다."
        )

    # 2회 이상: 반복 성과 수준을 수치로 구분
    if x["ge5"] >= 2 or (x["ge3"] >= 2 and x["ge3"] / max(x["count"], 1) >= 0.5):
        return (
            f"{subject} {scope} {x['count']}회 운영 중 300만원 이상 {x['ge3']}회"
            + (f", 500만원 이상 {x['ge5']}회" if x["ge5"] else "")
            + f", 평균 {compact_money(x['avg_amt'])}, 최고 {compact_money(x['max_amt'])}{target_part}{price_part}의 성과를 기록해 "
              f"동시즌 반복 성과 확인. 당시와 유사한 가격 조건 확보 시 동일 상품 재운영 우선 검토, "
              f"{action_product}으로 신규·유사신규 TEST 확대 검토."
        )

    return (
        f"{subject} {scope} {x['count']}회 운영 중 300만원 이상 {x['ge3']}회, 평균 {compact_money(x['avg_amt'])}, "
        f"최고 {compact_money(x['max_amt'])}{target_part}{price_part}의 성과가 확인. 반복 고성과로 단정하기에는 표본이 제한적이므로 "
        f"동일 상품 또는 {action_product}을 추가 TEST 후 재현 여부 확인 필요."
    )

def _seasonal_action_sentence(products_all: pd.DataFrame, week_end):
    """실제 시즌 고성과 상품을 1회 성공 사례와 반복 검증 사례로 구분해 구체적 상품 조건까지 제안."""
    items = _seasonal_last_year_evidence(products_all, week_end)
    if not items:
        return None

    selected = []
    used_groups = set()
    for x in items:
        if x["group"] in used_groups:
            continue
        selected.append(x)
        used_groups.add(x["group"])
        if len(selected) >= 2:
            break

    if not selected:
        return None

    _season_lines = []
    _season_seen = set()
    for x in selected:
        _line = "• " + _clean_seg_display_text(_season_single_or_repeat_sentence(x))
        _key = re.sub(r"\s+", " ", _line).strip()
        if _key not in _season_seen:
            _season_seen.add(_key)
            _season_lines.append(_line)
    return "\n".join(_season_lines)


def _last_year_same_week_sourcing_table(
    products_all: pd.DataFrame,
    week_df: pd.DataFrame,
    week_end,
) -> pd.DataFrame:
    """선택 주차와 동일한 전년 ISO 주차의 실제 발송 상품 중 300만원 이상 상품을 제안합니다."""
    output_columns = [
        "전년 기준기간", "발송일", "상품명", "당시 혜택가",
        "주문금액", "성과등급", "당시 타겟", "소싱 제안",
    ]
    if products_all is None or products_all.empty:
        return pd.DataFrame(columns=output_columns)

    product_col = first_col(products_all, ["상품명", "MMS 상품명", "상품"])
    amount_col = first_col(products_all, ["주문금액", "거래액", "매출"])
    history_date_col = first_col(products_all, ["_date", "발송일", "발송일자", "일자", "날짜"])
    price_col = first_col(
        products_all,
        [
            "멤버십 혜택가", "멤버십혜택가", "혜택가", "최종혜택가",
            "행사가", "판매가", "MMS혜택가", "MMS 혜택가", "실판매가",
        ],
    )
    if not product_col or not amount_col or not history_date_col:
        return pd.DataFrame(columns=output_columns)

    current_dates = pd.Series(dtype="datetime64[ns]")
    if week_df is not None and not week_df.empty:
        week_date_col = first_col(week_df, ["_date", "발송일", "발송일자", "일자", "날짜"])
        if week_date_col:
            current_dates = pd.to_datetime(week_df[week_date_col], errors="coerce").dropna()
    current_anchor = current_dates.min() if not current_dates.empty else pd.to_datetime(week_end, errors="coerce")
    if pd.isna(current_anchor):
        return pd.DataFrame(columns=output_columns)

    iso = pd.Timestamp(current_anchor).isocalendar()
    prior_iso_year = int(iso.year) - 1
    try:
        prior_start = pd.Timestamp(datetime.fromisocalendar(prior_iso_year, int(iso.week), 1)).normalize()
    except ValueError:
        prior_anchor = (pd.Timestamp(current_anchor) - pd.DateOffset(years=1)).normalize()
        prior_start = prior_anchor - pd.Timedelta(days=int(prior_anchor.weekday()))
    prior_end = prior_start + pd.Timedelta(days=6)

    history = products_all.copy()
    history["_source_date"] = pd.to_datetime(history[history_date_col], errors="coerce").dt.normalize()
    history["_source_amount"] = pd.to_numeric(history[amount_col], errors="coerce").fillna(0)
    history = history[
        history["_source_date"].between(prior_start, prior_end, inclusive="both")
        & history[product_col].notna()
        & (history["_source_amount"] >= 3_000_000)
    ].copy()
    if history.empty:
        return pd.DataFrame(columns=output_columns)

    # 동일 상품이 여러 타겟에 발송된 경우 주문금액이 가장 높았던 실제 발송행을 대표로 사용합니다.
    best_indices = history.groupby(product_col, dropna=True)["_source_amount"].idxmax()
    best_rows = history.loc[best_indices].sort_values("_source_amount", ascending=False).head(10)
    period_text = f"{prior_start:%Y-%m-%d}~{prior_end:%Y-%m-%d}"

    rows = []
    for _, row in best_rows.iterrows():
        target_parts = []
        gender = _clean_text_value(row.get("성별", ""))
        age = clean_identifier_value(row.get("연령", ""))
        seg = clean_identifier_value(row.get("SEG", ""))
        if gender:
            target_parts.append(gender)
        if age:
            target_parts.append(age)
        if seg:
            target_parts.append(f"SEG{seg}" if not str(seg).upper().startswith("SEG") else str(seg))

        amount = float(row["_source_amount"])
        price = pd.to_numeric(pd.Series([row.get(price_col, pd.NA)]), errors="coerce").iloc[0] if price_col else pd.NA
        grade = product_grade(amount)
        direction = (
            "핵심 고성과 상품 기준 동일 상품 재소싱 또는 유사 구성 신규 TEST"
            if amount >= 5_000_000
            else "우수 성과 상품 기준 동일 상품 재소싱 또는 유사 구성 신규 TEST"
        )
        rows.append({
            "전년 기준기간": period_text,
            "발송일": row["_source_date"].strftime("%Y-%m-%d"),
            "상품명": _safe_product_label(row[product_col]),
            "당시 혜택가": f"{float(price):,.0f}원" if pd.notna(price) else "-",
            "주문금액": compact_money(amount),
            "성과등급": grade,
            "당시 타겟": " ".join(target_parts) or "-",
            "소싱 제안": direction,
        })

    return pd.DataFrame(rows, columns=output_columns)


def _md_recommendation_tables(products_all: pd.DataFrame, week_df: pd.DataFrame, week_end):
    """MD 의사결정용: 재편성 추천 / 신규·유사신규 소싱 제안 데이터."""
    rec_rows = []

    if products_all is None or products_all.empty:
        return pd.DataFrame(), pd.DataFrame()

    pcol = first_col(products_all, ["상품명", "MMS 상품명", "상품"])
    acol = first_col(products_all, ["주문금액", "거래액", "매출"])
    dcol = first_col(products_all, ["발송일", "발송일자", "일자", "날짜"])
    price_col = first_col(products_all, ["멤버십 혜택가", "멤버십혜택가", "혜택가", "최종혜택가", "행사가", "판매가", "MMS혜택가", "MMS 혜택가", "실판매가"])
    if not pcol or not acol:
        return pd.DataFrame(), pd.DataFrame()

    tmp = products_all.copy()
    tmp[acol] = pd.to_numeric(tmp[acol], errors="coerce").fillna(0)
    if dcol:
        tmp[dcol] = pd.to_datetime(tmp[dcol], errors="coerce")
        # 선택 주차 종료일 이후의 미래 이력은 재편성 추천 누적값에 포함하지 않음
        _cutoff = pd.to_datetime(week_end, errors="coerce")
        if pd.notna(_cutoff):
            tmp = tmp[tmp[dcol].notna() & (tmp[dcol] <= _cutoff)].copy()

    _week_product_col = first_col(week_df, ["상품명", "MMS 상품명", "상품"]) if week_df is not None else None
    _week_products = set(week_df[_week_product_col].dropna().astype(str)) if _week_product_col and not week_df.empty else set()

    tmp = _attach_product_master_keys(tmp)
    for _master_key, g in tmp.groupby("_product_master_key", dropna=True):
        pname = str(g[pcol].dropna().iloc[-1]) if pcol in g.columns and g[pcol].notna().any() else str(_master_key)
        if not _clean_text_value(pname):
            continue
        if _week_products and str(pname) not in _week_products:
            continue
        cnt = len(g)
        ge3 = int((g[acol] >= 3_000_000).sum())
        ge5 = int((g[acol] >= 5_000_000).sum())
        avg_amt = float(g[acol].mean()) if cnt else 0
        max_amt = float(g[acol].max()) if cnt else 0
        last_date = g[dcol].max() if dcol else pd.NaT
        days = None
        if dcol and pd.notna(last_date):
            try:
                days = max(0, (pd.Timestamp(week_end).normalize() - pd.Timestamp(last_date).normalize()).days)
            except Exception:
                days = None
        if ge5 >= 1 or ge3 >= 2:
            price_txt = ""
            if price_col:
                vals = pd.to_numeric(g[price_col], errors="coerce").dropna()
                if not vals.empty:
                    price_txt = f"{vals.mean():,.0f}원"
            rec_rows.append({
                "상품": _safe_product_label(pname),
                "운영횟수": cnt,
                "300만원↑": ge3,
                "500만원↑": ge5,
                "평균매출": compact_money(avg_amt),
                "최고매출": compact_money(max_amt),
                "최근 미편성": f"{days}일" if days is not None and days > 0 else "-",
                "과거 평균 혜택가": price_txt or "-"
            })

    rec_df = pd.DataFrame(rec_rows)
    if not rec_df.empty:
        rec_df = rec_df.sort_values(["500만원↑", "300만원↑", "운영횟수"], ascending=False).head(15)
    src_df = _last_year_same_week_sourcing_table(products_all, week_df, week_end)
    return rec_df, src_df


def _clean_seg_display_text(s: str) -> str:
    """SEG 숫자가 1.0/2.0/3.0으로 노출되는 문제 및 조사 오류 보정."""
    s = str(s)
    s = re.sub(r"\b(남성|여성)\s*(3040|5060)\s+([123])\.0\b", r"\1 \2 SEG\3", s)
    s = re.sub(r"\bSEG\s*([123])\.0\b", r"SEG\1", s, flags=re.I)
    s = re.sub(r"선풍기·서큘레이터으로", "선풍기·서큘레이터로", s)
    s = re.sub(r"선풍기·서큘레이터을", "선풍기·서큘레이터를", s)
    return s


def _normalize_core_product_name(name: str) -> str:
    """
    코드 변경 전후 동일 상품 판정을 위한 핵심 상품명 정규화.
    단순 접두어/프로모션 문구만 제거하며 모델/용량/수량/본품 구성은 유지한다.
    """
    s = _clean_text_value(name).lower()
    s = re.sub(r"\[(?:m|단독|무료배송|쇼라[^\]]*|특별혜택가)\]", " ", s)
    s = re.sub(r"★\s*단독", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _extract_model_tokens(name: str):
    """모델명 후보 추출. 영문+숫자 조합을 우선 식별."""
    s = _clean_text_value(name).upper()
    toks = re.findall(r"\b[A-Z]{1,6}[-_/]?[A-Z0-9]{2,}\b", s)
    # 지나치게 일반적인 토큰 제거
    bad = {"MMS", "NEW", "SET", "EA", "ML", "KG"}
    return tuple(sorted(set(t for t in toks if t not in bad)))


def _extract_quantity_signature(name: str):
    """
    용량/수량/구성 시그니처.
    120포, 3통, 500ml, 20캔, 36개, 1+1, 3+3 등 핵심 구성 차이를 유지한다.
    """
    s = _clean_text_value(name).lower()
    pats = [
        r"\d+(?:\.\d+)?\s*(?:ml|l|g|kg|포|통|캔|개|매|롤|팩|봉|병|입|개월|인치)",
        r"\d+\s*[x×]\s*\d+",
        r"\d+\s*\+\s*\d+",
    ]
    vals = []
    for p in pats:
        vals.extend(re.findall(p, s))
    return tuple(sorted(set(re.sub(r"\s+", "", v) for v in vals)))


def _extract_gift_signature(name: str):
    """
    증정/추가 구성 식별.
    증정품이 달라도 본품은 동일할 수 있으므로 상품 마스터는 연결 가능하되,
    운영 구성은 별도 variant로 기록한다.
    """
    s = _clean_text_value(name).lower()
    gift_markers = ["증정", "추가증정", "+", "보조배터리", "리필", "사은품"]
    hits = [m for m in gift_markers if m in s]
    return tuple(sorted(set(hits)))


def _get_product_code_columns(df: pd.DataFrame):
    shora = first_col(df, ["쇼라코드", "쇼핑라운지코드", "상품코드", "샵바이코드"])
    alpha = first_col(df, ["알파코드", "알파상품코드"])
    return shora, alpha


def _product_master_key_from_row(row, shora_col=None, alpha_col=None, name_col=None):
    """
    상품 마스터키 판정:
    1) 동일 코드면 동일상품
    2) 코드가 달라도 모델명 + 핵심 상품명 + 용량/수량 시그니처가 동일하면 과거 이력 연결
    3) 구성/모델/용량이 다르면 별도 상품
    """
    name = _clean_text_value(row.get(name_col, "")) if name_col else ""
    core = _normalize_core_product_name(name)
    models = _extract_model_tokens(name)
    qty = _extract_quantity_signature(name)

    shora = _clean_text_value(row.get(shora_col, "")) if shora_col else ""
    alpha = _clean_text_value(row.get(alpha_col, "")) if alpha_col else ""

    # 코드가 있으면 우선 코드 기반 키
    if shora:
        code_key = f"SHORA:{shora}"
    elif alpha:
        code_key = f"ALPHA:{alpha}"
    else:
        code_key = ""

    # 실질 동일성 비교용 fingerprint
    # 모델명이 있으면 모델+수량을 강하게 사용
    if models:
        fp = f"MODEL:{'|'.join(models)}::QTY:{'|'.join(qty)}"
    else:
        # 모델명이 없으면 핵심명+수량
        fp = f"NAME:{core}::QTY:{'|'.join(qty)}"

    return {
        "code_key": code_key,
        "fingerprint": fp,
        "core_name": core,
        "models": models,
        "qty": qty,
        "gift_sig": _extract_gift_signature(name),
    }


def _attach_product_master_keys(df: pd.DataFrame):
    """
    각 행에 _product_master_key / _product_variant_key 추가.
    코드가 바뀌었더라도 fingerprint가 동일하면 동일 master로 묶는다.
    증정/추가구성은 variant에서 분리한다.
    """
    if df is None or df.empty:
        return df

    out = df.copy()
    name_col = first_col(out, ["상품명", "MMS 상품명", "상품"])
    if not name_col:
        out["_product_master_key"] = ""
        out["_product_variant_key"] = ""
        return out

    shora_col, alpha_col = _get_product_code_columns(out)

    meta = []
    for _, row in out.iterrows():
        meta.append(_product_master_key_from_row(row, shora_col, alpha_col, name_col))

    tmp = pd.DataFrame(meta, index=out.index)

    # 동일 fingerprint가 여러 코드에 걸쳐 있으면 같은 master로 연결
    fp_to_master = {}
    for idx, r in tmp.iterrows():
        fp = r["fingerprint"]
        code = r["code_key"]
        if fp not in fp_to_master:
            fp_to_master[fp] = code or fp

    out["_product_master_key"] = [fp_to_master.get(r["fingerprint"], r["code_key"] or r["fingerprint"]) for _, r in tmp.iterrows()]
    out["_product_variant_key"] = [
        f"{out.loc[idx, '_product_master_key']}::GIFT:{'|'.join(r['gift_sig'])}"
        for idx, r in tmp.iterrows()
    ]
    return out


def _sentence_product_master_key(sentence: str, products_all: pd.DataFrame):
    """
    추천 문장에 포함된 실제 상품명을 찾아 상품 마스터키 반환.
    상품명 유사도 병합은 사용하지 않고, 실제 데이터에 존재하는 상품명 일치 → master key 매핑만 사용.
    """
    if products_all is None or products_all.empty:
        return "", ""

    d = _attach_product_master_keys(products_all.copy())
    pcol = first_col(d, ["상품명", "MMS 상품명", "상품"])
    if not pcol or "_product_master_key" not in d.columns:
        return "", ""

    s = str(sentence)
    candidates = []
    for _, r in d[[pcol, "_product_master_key"]].dropna(subset=[pcol]).drop_duplicates().iterrows():
        pname = _clean_text_value(r[pcol])
        if pname and pname in s:
            candidates.append((len(pname), pname, _clean_text_value(r["_product_master_key"])))

    if not candidates:
        return "", ""
    candidates.sort(reverse=True)
    _, pname, key = candidates[0]
    return key, pname


def _extract_recent_unassigned_days(sentence: str):
    m = re.search(r"최근\s*(\d+)일간\s*미편성", str(sentence))
    return int(m.group(1)) if m else None




def _v4468_ensure_recommendation_action(sentences):
    """재편성 우선 후보가 액션 없이 끝나는 경우 누적 검증 수준에 맞는 최소 실행 액션을 보장."""
    out = []
    for raw in sentences or []:
        s = str(raw or "").strip()
        if "차주 재편성 우선 후보" in s and ">" not in s:
            m = re.search(r"500만원 이상\s*(\d+)회", s)
            ge5 = int(m.group(1)) if m else 0
            if ge5 >= 2:
                s += " > 반복 고성과 이력을 바탕으로 최근 고성과 타겟·SEG 조건 우선 유지 및 미발송 SEG 확대 TEST 검토"
            else:
                s += " > 최근 고성과 조건 유지 후 1회 추가 편성해 성과 재현 여부 확인 필요"
        out.append(s)
    return out

def _v4468_similarity_tokens(name: str):
    """유사상품 충돌 판정용 핵심 토큰."""
    s = _weekly_short_display_name(name or "", max_len=120)
    s = re.sub(r"[\[\]\(\)\/_,+\-]", " ", s)
    stop = {
        "상품","세트","택1","증정","총","리미티드","에디션","단독","특가","남성","여성",
        "공용","외","및","겸용","신규","유사신규","발굴","과거","동시점","운영","기록"
    }
    toks = []
    synonym = {
        "우산": "우양산", "양산": "우양산", "우양산": "우양산",
        "써큘레이터": "서큘레이터", "에어써큘팬": "서큘레이터", "서큘레이터": "서큘레이터",
    }
    for tok in re.split(r"\s+", s):
        tok = tok.strip()
        if len(tok) < 2 or tok in stop:
            continue
        toks.append(synonym.get(tok, tok))
    return set(toks)

def _v4468_similar_product_name(a: str, b: str) -> bool:
    """exact key 외 alias/token 기준 유사상품 판정."""
    ta, tb = _v4468_similarity_tokens(a), _v4468_similarity_tokens(b)
    if not ta or not tb:
        return False
    inter = ta & tb
    ratio = len(inter) / max(1, min(len(ta), len(tb)))
    return len(inter) >= 2 and ratio >= 0.6

def _v4468_repeated_underperformer_names(products_all: pd.DataFrame, week_end):
    """기준일 이전 누적 2회 이상, 300만원 이상 0회인 반복부진 상품명."""
    if products_all is None or products_all.empty:
        return []
    d = _attach_product_master_keys(products_all.copy())
    d["_date_guard"] = pd.to_datetime(d["_date"], errors="coerce")
    d = d[d["_date_guard"].notna() & (d["_date_guard"] <= pd.to_datetime(week_end))]
    names = []
    for _, g in d.groupby("_product_master_key"):
        vals = pd.to_numeric(g["주문금액"], errors="coerce").fillna(0)
        if len(vals) >= 2 and int((vals >= 3_000_000).sum()) == 0:
            pcol = _weekly_product_col(g)
            if pcol:
                n = str(g.iloc[-1].get(pcol, "") or "")
                if n:
                    names.append(n)
    return names

def _v4468_guard_season_conflicts(sentences, products_all: pd.DataFrame, week_end):
    """반복부진 유사상품을 시즌 추천의 동일상품 성공사례로 다시 추천하는 충돌 방지."""
    bad_names = _v4468_repeated_underperformer_names(products_all, week_end)
    if not bad_names:
        return list(sentences or [])
    out = []
    for raw in sentences or []:
        s = str(raw or "")
        if any(k in s for k in ("신규·유사신규 발굴", "동시즌", "시즌")):
            conflict = any(_v4468_similar_product_name(s, bad) for bad in bad_names)
            if conflict:
                s = s.replace(
                    "단일 사례로 반복성을 단정하기보다",
                    "이후 반복 성과까지 함께 고려해 동일 상품의 재현성을 단정하지 않고"
                )
                s = re.sub(
                    r"동일 상품 재운영(?:을)? 우선 검토",
                    "동일 상품 재운영보다 당시 가격·기능 조건을 참고한 신규·유사신규 TEST 검토",
                    s
                )
        out.append(s)
    return out

def _v4468_compact_report_text(text: str) -> str:
    """모든 보고서 출력 경로에 표시용 상품명 축약을 공통 적용."""
    s = str(text or "")
    rules = [
        (r"빙그레\s+붕어싸만코[^\n,·]*?\(총\s*12개\)", "빙그레 붕어싸만코 아이스크림 12개"),
        (r"메디트리\s+이뮨원샷\s+올인원\s+멀티비타민\s+앰플\s+2박스", "메디트리 이뮨원샷 멀티비타민 2박스"),
        (r"마켓임당\s+병천\s+순대국밥\s+180g\s*[xX×]\s*8봉", "병천 순대국밥 8봉"),
        (r"1\+1\s+초경량\s+3단\s+자동\s+우산\s+양산\s+겸용[_\s-]*접이식\s+암막\s+우양산", "1+1 초경량 3단 자동 암막 우양산"),
        (r"CJ\s+햇반\s+윤기가득쌀밥\s+210g\s*[xX×]\s*36개", "CJ 햇반 윤기가득쌀밥 36개"),
        (r"온더바디\s+발을씻자\s+풋샴푸\s+385ml\s*[xX×]\s*3개\s*\([^)]*\)", "온더바디 발을씻자 풋샴푸 3개"),
        (r"더나함\s+순살\s+장어탕(?:\s+리뉴얼!?|\s+600g|\s+용량UP)*\s*10팩(?:세트)?", "더나함 순살 장어탕 10팩"),
        (r"풀무원\s+탄산수/탄산음료\s+브리지톡\s+500mL\s*[xX×]\s*20병\s*\([^)]*\)", "풀무원 브리지톡 500ml 20병"),
        (r"AHC\s+프리미어\s+아이크림\s+커버쿠션\s+본품\s*\(15g\)\s*\(\+?리필\s*15g\)", "AHC 프리미어 아이크림 커버쿠션"),
    ]
    for pat, repl in rules:
        s = re.sub(pat, repl, s, flags=re.I)
    return s

def _v4468_naturalize_report_text(text: str) -> str:
    """조사 오류와 일부 어색한 보고체만 보수적으로 정리."""
    s = str(text or "")
    s = re.sub(r"(만원|천만원|백만원|원)로\s+([0-9.]+배)", r"\1으로 \2", s)
    s = s.replace("반복 고성과가 확인", "반복 고성과 확인")
    s = s.replace(
        "해당 타겟 내 운영 안정성이 확인된 상품으로,",
        "동일 타겟 내 반복 성과 및 운영 안정성 확인 >"
    )
    s = s.replace(
        "동일 성별·연령에서 반복 성과가 유지돼 동일 타겟 내 반복 성과 및 운영 안정성 확인 >",
        "동일 타겟 내 반복 성과 및 운영 안정성 확인 >"
    )
    s = s.replace("병행할 수 있습니다.", "병행 가능")
    s = s.replace("검토하는 것이 적절합니다.", "검토 필요")
    return s

def _merge_same_product_recommendations(sentences, products_all: pd.DataFrame):
    """
    모든 주차 공통:
    동일 상품 마스터가 '즉시 재편성 / 최근 미편성 / 동시즌 / 시즌성'에 중복 등장하면 1개로 통합.
    코드가 다르더라도 실질 동일 product master면 통합하고, 다른 master는 절대 합치지 않음.
    """
    if not sentences:
        return sentences

    groups = {}
    no_product = []
    order = []

    for raw in sentences:
        s = _clean_seg_display_text(str(raw).strip())
        if not s:
            continue
        key, pname = _sentence_product_master_key(s, products_all)
        if not key:
            no_product.append(s)
            continue
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append((s, pname))

    merged = []
    for key in order:
        items = groups[key]
        if len(items) == 1:
            merged.append(items[0][0])
            continue

        # 가장 근거가 풍부한 문장을 기본으로 선택
        def score(x):
            s = x[0]
            val = 0
            if "동시즌" in s: val += 10
            if "300만원 이상" in s: val += 4
            if "500만원 이상" in s: val += 5
            if "평균" in s and "최고" in s: val += 4
            if "혜택가" in s or "가격" in s: val += 4
            if "타겟" in s or "SEG" in s: val += 3
            if "미편성" in s: val += 2
            return val

        items = sorted(items, key=score, reverse=True)
        base_sentence = items[0][0]

        # 다른 중복 문장에서 최근 미편성 기간만 유용한 근거로 흡수
        days = None
        for s, _ in items:
            d = _extract_recent_unassigned_days(s)
            if d is not None:
                days = max(days or 0, d)

        if days is not None and "미편성" not in base_sentence:
            # 마지막 액션 문장 전에 자연스럽게 삽입
            marker_candidates = [
                "현재 판매 가능 여부",
                "당시와 유사한 가격 조건",
                "동일 상품 재운영",
                "신규·유사신규 TEST",
            ]
            inserted = False
            for marker in marker_candidates:
                pos = base_sentence.find(marker)
                if pos > 0:
                    prefix = base_sentence[:pos].rstrip()
                    suffix = base_sentence[pos:]
                    if prefix.endswith("."):
                        base_sentence = prefix + f" 최근 {days}일간 미편성된 상태이며, " + suffix
                    else:
                        base_sentence = prefix + f", 최근 {days}일간 미편성된 상태이며, " + suffix
                    inserted = True
                    break
            if not inserted:
                base_sentence += f" 최근 {days}일간 미편성된 상태입니다."

        merged.append(base_sentence)

    # 상품을 특정하지 않는 카테고리/신규소싱 제안은 유지하되 완전 동일 문장 제거
    merged.extend(no_product)
    final, seen = [], set()
    for s in merged:
        k = re.sub(r"\s+", " ", s).strip()
        if k not in seen:
            seen.add(k)
            final.append(s)
    return final

def _weekly_table_title(title: str):
    """주간실적의 표 제목을 카드 폭 기준 가운데 정렬합니다."""
    st.markdown(
        (
            "<div style='width:100%; text-align:center; "
            "font-weight:700; font-size:1.05rem; "
            "margin:0.45rem 0 0.35rem 0;'>"
            f"{title}</div>"
        ),
        unsafe_allow_html=True,
    )


def _style_weekly_category_total(df: pd.DataFrame):
    """대/중카테고리 총합계: 배경색을 건드리지 않고 Bold만 적용."""
    def _row_style(row):
        values = [_clean_text_value(v) for v in row.tolist()]
        if any(v == "총합계" for v in values):
            # 배경색 지정 금지: Streamlit 기본 흰 배경 유지
            return ["font-weight: 800 !important;" for _ in row]
        return ["" for _ in row]

    try:
        sortable = _numeric_sortable_dataframe(df)
        styler = sortable if hasattr(sortable, "apply") else df.style
        return styler.apply(_row_style, axis=1)
    except Exception:
        return df


def _get_query_param(name: str, default: str = "") -> str:
    """Streamlit query param을 문자열로 안전하게 읽습니다."""
    try:
        value = st.query_params.get(name, default)
        if isinstance(value, list):
            return str(value[-1]) if value else default
        return str(value) if value is not None else default
    except Exception:
        return default


def _set_weekly_deeplink(year: int, week: str) -> None:
    """현재 주간실적 선택값을 URL에 반영합니다."""
    try:
        st.query_params["menu"] = "weekly"
        st.query_params["year"] = str(int(year))
        st.query_params["week"] = str(week)
    except Exception:
        pass


def _get_secret_value(*names):
    """Streamlit Secrets → 환경변수 순으로 안전하게 인증값 조회."""
    for name in names:
        try:
            value = st.secrets.get(name)
            if value:
                return str(value).strip()
        except Exception:
            pass
        value = os.getenv(name)
        if value:
            return str(value).strip()
    return None


def _naver_trend_credentials():
    """
    NAVER API HUB 인증정보.
    권장 Secrets:
      NAVER_API_HUB_CLIENT_ID
      NAVER_API_HUB_CLIENT_SECRET
    """
    cid = _get_secret_value(
        "NAVER_API_HUB_CLIENT_ID",
        "NAVER_API_CLIENT_ID",
    )
    secret = _get_secret_value(
        "NAVER_API_HUB_CLIENT_SECRET",
        "NAVER_API_CLIENT_SECRET",
    )
    return cid, secret


def _naver_trend_seed_catalog(month: int):
    """
    Shopping Insight는 '임의의 실시간 인기 키워드 목록'을 반환하는 API가 아니라
    지정한 키워드의 쇼핑 클릭 추이를 조회하는 API이므로,
    현재 월/시즌에 맞는 후보군을 코드 내부에서 자동 선정해 상승폭을 비교한다.
    """
    common = [
        ("생필품", "50000008", ["휴지", "세제", "샴푸", "치약", "생수"]),
        ("건강식품", "50000006", ["유산균", "비타민", "오메가3", "단백질", "건강기능식품"]),
        ("디지털가전", "50000003", ["무선이어폰", "면도기", "소형가전", "마사지기", "로봇청소기"]),
    ]
    seasonal = {
        1: [("겨울", "50000003", ["온풍기", "전기요", "가습기", "히터", "온열매트"])],
        2: [("신학기", "50000003", ["태블릿", "노트북", "이어폰", "백팩", "책상"])],
        3: [("봄", "50000000", ["봄자켓", "트렌치코트", "운동화", "청소기", "공기청정기"])],
        4: [("나들이", "50000000", ["선크림", "운동화", "바람막이", "캠핑용품", "도시락"])],
        5: [("가정의달", "50000006", ["건강식품", "안마기", "화장품세트", "소형가전", "선물세트"])],
        6: [("초여름", "50000003", ["선풍기", "서큘레이터", "제습기", "선크림", "냉감티셔츠"])],
        7: [
            ("휴가", "50000005", ["캐리어", "여행가방", "여행용파우치", "기내용캐리어", "보스턴백"]),
            ("여름뷰티", "50000002", ["선스틱", "선크림", "선쿠션", "쿨링화장품", "데오드란트"]),
            ("여름가전", "50000003", ["휴대용선풍기", "서큘레이터", "제습기", "냉풍기", "미니선풍기"]),
            ("여름패션", "50000000", ["냉감티셔츠", "기능성티셔츠", "래쉬가드", "샌들", "아쿠아슈즈"]),
        ],
        8: [
            ("휴가", "50000005", ["캐리어", "여행가방", "여행용파우치", "기내용캐리어", "보스턴백"]),
            ("여름뷰티", "50000002", ["선스틱", "선크림", "선쿠션", "데오드란트", "쿨링화장품"]),
            ("여름가전", "50000003", ["휴대용선풍기", "서큘레이터", "제습기", "냉풍기", "미니선풍기"]),
        ],
        9: [("추석", "50000006", ["선물세트", "한우", "건강식품", "과일세트", "홍삼"])],
        10: [("가을", "50000000", ["가디건", "경량패딩", "등산복", "온열매트", "가습기"])],
        11: [("겨울준비", "50000003", ["온풍기", "전기요", "가습기", "패딩", "온열매트"])],
        12: [("연말", "50000006", ["선물세트", "홈파티", "와인잔", "향수", "소형가전"])],
    }
    return seasonal.get(month, []) + common


def _naver_shopping_keyword_scores(as_of_date, timeout=8):
    """
    NAVER API HUB Shopping Insight의 키워드별 트렌드 조회.
    최근 7일 평균 관심도 vs 직전 7일 평균 관심도를 비교해 상승률 계산.
    인증정보/통신/API 응답 문제 시 [] 반환 → 기존 대시보드에는 영향 없음.
    """
    cid, secret = _naver_trend_credentials()
    if not cid or not secret:
        return []

    end = pd.Timestamp(as_of_date).normalize()
    start = end - pd.Timedelta(days=13)

    url = "https://naverapihub.apigw.ntruss.com/shopping/v1/category/keywords"
    headers = {
        "X-NCP-APIGW-API-KEY-ID": cid,
        "X-NCP-APIGW-API-KEY": secret,
        "Content-Type": "application/json",
    }

    output = []
    for theme, category_id, keywords in _naver_trend_seed_catalog(int(end.month)):
        # API는 한 요청에 복수 keyword group을 받을 수 있으므로 최대 5개씩 묶음.
        keyword_groups = [
            {"name": kw, "param": [kw]}
            for kw in keywords[:5]
        ]
        payload = {
            "startDate": start.strftime("%Y-%m-%d"),
            "endDate": end.strftime("%Y-%m-%d"),
            "timeUnit": "date",
            "category": str(category_id),
            "keyword": keyword_groups,
        }
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
            if resp.status_code != 200:
                continue
            data = resp.json()
        except Exception:
            continue

        for result in data.get("results", []):
            title = str(result.get("title", "")).strip()
            points = result.get("data", []) or []
            if not title or len(points) < 8:
                continue
            vals = []
            for p in points:
                try:
                    vals.append((pd.Timestamp(p.get("period")), float(p.get("ratio", 0))))
                except Exception:
                    pass
            vals = sorted(vals, key=lambda x: x[0])
            if len(vals) < 8:
                continue
            recent = [v for _, v in vals[-7:]]
            previous = [v for _, v in vals[-14:-7]] if len(vals) >= 14 else [v for _, v in vals[:-7]]
            if not previous:
                continue
            recent_avg = sum(recent) / len(recent)
            prev_avg = sum(previous) / len(previous)
            growth = ((recent_avg - prev_avg) / prev_avg * 100) if prev_avg > 0 else None
            output.append({
                "theme": theme,
                "keyword": title,
                "recent_avg": recent_avg,
                "prev_avg": prev_avg,
                "growth": growth,
            })

    # 최근 관심도와 상승률을 함께 반영하되, 전주 평균 0은 강한 트렌드로 단정하지 않음.
    output = [x for x in output if x["growth"] is not None]
    return sorted(
        output,
        key=lambda x: (x["growth"], x["recent_avg"]),
        reverse=True,
    )


def _match_trend_to_mms_history(keyword: str, products_all: pd.DataFrame, week_end):
    """
    외부 트렌드 키워드를 내부 MMS 과거 이력과 교차검증.
    키워드 직접 포함 + 일부 대표 동의어 매핑만 사용하며, 근거가 없으면 None.
    """
    aliases = {
        "기내용캐리어": ["캐리어"],
        "여행가방": ["캐리어", "여행가방"],
        "휴대용선풍기": ["선풍기", "써큘레이터", "서큘레이터"],
        "미니선풍기": ["선풍기"],
        "냉감티셔츠": ["냉감", "드라이셀", "기능성", "언더셔츠"],
        "기능성티셔츠": ["기능성", "드라이셀", "언더셔츠"],
        "선스틱": ["선스틱"],
        "선크림": ["선크림"],
        "선쿠션": ["선쿠션"],
        "무선이어폰": ["이어폰", "블루투스"],
        "면도기": ["면도기"],
        "유산균": ["유산균", "락토핏", "BNR17"],
    }
    terms = aliases.get(keyword, [keyword])
    pattern = "|".join(re.escape(x) for x in terms if x)
    if not pattern:
        return None

    df = products_all.copy()
    df["_date2"] = pd.to_datetime(df["_date"], errors="coerce")
    hist = df[
        df["상품명"].fillna("").astype(str).str.contains(pattern, case=False, regex=True)
        & df["_date2"].notna()
        & (df["_date2"] <= week_end)
    ].copy()
    if hist.empty:
        return None

    hist["_amt"] = pd.to_numeric(hist["주문금액"], errors="coerce").fillna(0)
    # 최소 한 번 300만원 이상이어야 'MMS 검증 근거'로 인정.
    if int((hist["_amt"] >= 3_000_000).sum()) < 1:
        return None

    price_col = first_col(hist, ["멤버십 혜택가", "행사가", "판매가", "혜택가"])
    if price_col:
        hist["_price"] = pd.to_numeric(hist[price_col], errors="coerce")
    else:
        hist["_price"] = pd.NA

    # 가장 성과가 좋은 실제 상품
    prod = (
        hist.groupby("상품명", as_index=False)
        .agg(
            운영횟수=("상품명", "size"),
            평균매출=("_amt", "mean"),
            최고매출=("_amt", "max"),
            고성과횟수=("_amt", lambda x: int((x >= 5_000_000).sum())),
            평균혜택가=("_price", "mean"),
        )
        .sort_values(["고성과횟수", "평균매출", "최고매출"], ascending=False)
    )
    if prod.empty:
        return None
    best = prod.iloc[0]
    pname = str(best["상품명"])
    ph = hist[hist["상품명"].astype(str) == pname].copy()

    # 해당 상품의 고성과 타겟
    target_cols = [c for c in ["성별", "연령", "SEG"] if c in ph.columns]
    target = ""
    target_amt = None
    if target_cols:
        tg = (
            ph.groupby(target_cols, dropna=False)["_amt"]
            .mean()
            .reset_index()
            .sort_values("_amt", ascending=False)
        )
        if not tg.empty:
            r = tg.iloc[0]
            bits = []
            if "성별" in target_cols:
                bits.append(str(r["성별"]))
            if "연령" in target_cols:
                bits.append(clean_identifier_value(r["연령"]))
            if "SEG" in target_cols:
                bits.append(str(r["SEG"]))
            target = " ".join(bits)
            target_amt = float(r["_amt"])

    hp = ph[ph["_amt"] >= 5_000_000]
    hp_price = (
        float(pd.to_numeric(hp["_price"], errors="coerce").mean())
        if not hp.empty and pd.to_numeric(hp["_price"], errors="coerce").notna().any()
        else None
    )

    return {
        "product": pname,
        "count": int(best["운영횟수"]),
        "avg_amt": float(best["평균매출"]),
        "max_amt": float(best["최고매출"]),
        "ge5": int(best["고성과횟수"]),
        "avg_price": float(best["평균혜택가"]) if pd.notna(best["평균혜택가"]) else None,
        "hp_price": hp_price,
        "target": target,
        "target_avg": target_amt,
    }


def _latest_trend_action_sentence(products_all: pd.DataFrame, week_end):
    """
    외부 최신 트렌드 + 내부 MMS 검증이 모두 있을 때만 차주 운영 제안 1건 생성.
    외부 API 실패/인증키 없음/내부 근거 없음 → None.
    """
    scores = _naver_shopping_keyword_scores(week_end)
    if not scores:
        return None

    # 상승률 20% 이상을 우선. 미달이면 '트렌드'로 강하게 표현하지 않음.
    for tr in scores[:12]:
        if tr["growth"] < 20:
            continue
        evidence = _match_trend_to_mms_history(tr["keyword"], products_all, week_end)
        if not evidence:
            continue

        price_bits = []
        if evidence["avg_price"] is not None:
            price_bits.append(f"과거 평균 혜택가 {evidence['avg_price']:,.0f}원")
        if evidence["hp_price"] is not None:
            price_bits.append(f"500만원 이상 고성과 회차 평균 {evidence['hp_price']:,.0f}원")
        price_text = ", ".join(price_bits)

        target_text = ""
        if evidence["target"]:
            target_text = f", 고성과 타겟 {evidence['target']}"
            if evidence["target_avg"] is not None:
                target_text += f" 평균 {compact_money(evidence['target_avg'])}"

        return (
            f"• NAVER 쇼핑 클릭 트렌드에서 최근 7일 '{tr['keyword']}' 관심도가 직전 7일 대비 "
            f"{tr['growth']:+.1f}% 상승했습니다. 내부 MMS 이력상 {_short_weekly_product_name(evidence['product'])}은 "
            f"{evidence['count']}회 운영, 평균 {compact_money(evidence['avg_amt'])}, 최고 {compact_money(evidence['max_amt'])}"
            + (f", 500만원 이상 {evidence['ge5']}회" if evidence["ge5"] else "")
            + target_text
            + (f", {price_text}" if price_text else "")
            + "의 성과가 확인. 최신 관심 상승과 과거 MMS 성과가 동시에 확인된 만큼 "
              "유사 가격대·구성의 동일/유사 상품을 고성과 타겟 중심으로 신규·유사신규 TEST하는 것이 적절합니다."
        )
    return None


def _has_final_consonant(text_value: str) -> bool:
    s = str(text_value or "").strip()
    if not s:
        return False
    ch = s[-1]
    code = ord(ch)
    if 0xAC00 <= code <= 0xD7A3:
        return (code - 0xAC00) % 28 != 0
    return False


def _topic_particle(text_value: str) -> str:
    return "은" if _has_final_consonant(text_value) else "는"


def _with_topic(text_value: str) -> str:
    s = str(text_value or "").strip()
    if not s:
        return s
    # 영문/숫자/모델명으로 끝나는 상품명은 조사를 직접 붙이지 않고 '상품은'으로 안전하게 처리
    last = s[-1]
    if not ("가" <= last <= "힣"):
        return f"{s} 상품은"
    return f"{s}{_topic_particle(s)}"


def _safe_product_label(name: str) -> str:
    return _weekly_short_display_name(name)

def _clean_text_value(value) -> str:
    """nan/None/NaT/빈 문자열을 화면에 노출하지 않음."""
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except Exception:
        pass
    s = str(value).strip()
    if s.lower() in {"nan", "none", "nat", "<na>"}:
        return ""
    return s


def _season_keyword_match_mask(series: pd.Series, labels: pd.Series | None = None):
    """
    상품명뿐 아니라 대카/중카까지 함께 보며 시즌 상품 탐지.
    상품명 키워드 누락을 보완하기 위한 공통 매칭용.
    """
    s = series.fillna("").astype(str)
    if labels is not None:
        s = s + " " + labels.fillna("").astype(str)
    patterns = {
        "캐리어·여행용품": r"캐리어|여행|파우치|보스턴백|트래블|기내용",
        "여행용 소형가전": r"여행용|휴대용|미니|면도기|드라이기|선풍기",
        "선케어": r"선크림|선스틱|선쿠션|자외선|선케어",
        "냉감·기능성 의류": r"냉감|쿨링|드라이셀|기능성|언더셔츠|에어리즘",
        "냉방가전": r"선풍기|써큘|서큘|냉풍|에어컨",
        "보양식·간편식": r"삼계탕|장어|갈비탕|국밥|간편식|즉석|냉동|보양식",
    }
    return patterns


def _repeat_operation_sentence(product_name: str, pw: pd.DataFrame):
    """금주 회차별 실적을 실제로 판정해 상품 운영 시사점 문장 생성."""
    sub = pw[pw["상품명"].astype(str) == str(product_name)].copy()
    if sub.empty or len(sub) < 2:
        return None
    sub["_date2"] = pd.to_datetime(sub["_date"], errors="coerce")
    if "시간대" in sub.columns:
        sub["_time_sort"] = sub["시간대"].astype(str)
    else:
        sub["_time_sort"] = ""
    sub = sub.sort_values(["_date2", "_time_sort"])
    vals = pd.to_numeric(sub["주문금액"], errors="coerce").fillna(0).tolist()
    if len(vals) < 2:
        return None

    seq_txt = " → ".join(compact_money(v) for v in vals)
    short = _safe_product_label(product_name)

    # 최근 3회 이상 연속 하락
    if len(vals) >= 3:
        recent3 = vals[-3:]
        decreasing = all(recent3[i] < recent3[i-1] for i in range(1, len(recent3)))
        drop = (recent3[0] - recent3[-1]) / recent3[0] if recent3[0] > 0 else 0
        if decreasing and drop >= 0.30:
            return (
                f"• {_with_topic(short)} 금주 {len(vals)}회 편성에서 회차별 주문금액이 {seq_txt}으로, "
                f"최근 3회 연속 하락하며 최초 대비 {drop*100:.0f}% 감소했습니다. "
                f"동일 상품의 반복 운영 성과 둔화가 확인돼 즉시 동일 조건 재편성보다 "
                f"최근 미발송 타겟·SEG 전환 TEST 또는 일정 기간 미편성 후 재운영하는 것이 적절합니다."
            )

    # 반복 성과 수준을 500만원 이상 반복 고성과와 300만원 이상 안정 성과로 구분
    if all(v >= 5_000_000 for v in vals):
        return (
            f"• {_with_topic(short)} 금주 {len(vals)}회 편성 모두 500만원 이상 기록, 회차별 주문금액은 "
            f"{seq_txt}으로 반복 고성과 확인 > 반복 편성에서도 고성과가 유지돼 최근 고성과 타겟·SEG 조건 중심 재편성 검토"
        )
    if all(v >= 3_000_000 for v in vals):
        return (
            f"• {_with_topic(short)} 금주 {len(vals)}회 편성 모두 300만원 이상을 기록했고 회차별 주문금액은 "
            f"{seq_txt}으로 안정적인 성과 유지 확인 > 500만원 이상 반복 고성과로 단정하지 않고 타겟·SEG별 성과를 비교해 우수 조건 중심 재편성 검토"
        )

    # 등락 반복
    return (
        f"• {_with_topic(short)} 금주 {len(vals)}회 편성의 회차별 주문금액은 {seq_txt}으로 편차가 확인. "
        f"단순 반복 횟수보다 각 회차의 성별·연령·SEG·가격 조건을 함께 비교해 고성과 조건을 선별한 뒤 재편성하는 것이 적절합니다."
    )


def _weekly_section_join(title: str, lines: list[str]) -> str:
    """섹션 내부는 붙이고, 섹션 사이는 한 줄 띄움."""
    clean = [str(x).strip() for x in lines if str(x).strip()]
    return title + ("\n" + "\n".join(clean) if clean else "")


def _weekly_normalize_product_key(name: str) -> str:
    """
    집계/중복판정용 상품키.
    표시용 축약과 분리하여 모델명·구성 차이로 다른 상품이 합쳐지는 것을 최소화.
    """
    s = str(name or "").strip().lower()
    s = re.sub(r"^\[m\]\s*", "", s)
    s = re.sub(r"^★단독\s*", "", s)
    s = re.sub(r"\s+", " ", s)
    return s



_V4467_DISPLAY_REPLACEMENTS = [
    (r"보랄\s+더\s+데일리\s+스탠드\s+에어서큘레이터(?:\s+[A-Z0-9\-/]+)?", "보랄 스탠드 에어서큘레이터"),
    (r"(?:독일\s+)?보랄\s+프리미엄\s+스탠드\s+3D\s+에어써큘팬(?:\(전자식\))?(?:\s*/?\s*[A-Z0-9\-/]+)?", "보랄 3D 스탠드 에어써큘팬"),
    (r"빙그레\s+붕어싸만코[^\n,·]*?\(총\s*12개\)", "빙그레 붕어싸만코 아이스크림 12개"),
    (r"CJ\s+햇반\s+윤기가득쌀밥\s+210g\s*[xX×]\s*36개", "CJ 햇반 윤기가득쌀밥 36개"),
    (r"메디트리\s+이뮨원샷\s+올인원\s+멀티비타민\s+앰플\s+2박스", "메디트리 이뮨원샷 멀티비타민 2박스"),
    (r"마켓임당\s+병천\s+순대국밥\s+180g\s*[xX×]\s*8봉", "병천 순대국밥 8봉"),
    (r"1\+1\s+초경량\s+3단\s+자동\s+우산\s+양산\s+겸용[_\s-]*접이식\s+암막\s+우양산", "1+1 초경량 3단 자동 암막 우양산"),
    (r"맛있는청년들\s+66갈비\s+국내산\s+한돈\s+냉동\s+한입/대패\s+삼겹살\s+1팩\(400g\)", "66갈비 한입/대패 삼겹살 400g"),
    (r"웅진식품\s+탄산수\s+더\s+빅토리아\s+500ml\s+16가지맛", "더 빅토리아 탄산수 500ml"),
    (r"온더바디\s+발을씻자\s+풋샴푸\s+385ml\s*[xX×]\s*3개\s*\([^)]*\)", "온더바디 발을씻자 풋샴푸 3개"),
    (r"더나함\s+순살\s+장어탕(?:\s+리뉴얼!?|\s+600g|\s+용량UP)*\s*10팩(?:세트)?", "더나함 순살 장어탕 10팩"),
    (r"풀무원\s+탄산수/탄산음료\s+브리지톡\s+500mL\s*[xX×]\s*20병\s*\([^)]*\)", "풀무원 브리지톡 500ml 20병"),
    (r"AHC\s+프리미어\s+아이크림\s+커버쿠션\s+본품\s*\(15g\)\s*\(\+?리필\s*15g\)", "AHC 프리미어 아이크림 커버쿠션"),
]

def _v4467_compact_display_name(name: str) -> str:
    # 표시명 전용 정리 함수. 원본 상품명/집계키는 변경하지 않는다.
    s = str(name or "").strip()
    for pat, repl in _V4467_DISPLAY_REPLACEMENTS:
        s = re.sub(pat, repl, s, flags=re.I)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def _weekly_short_display_name(name: str, max_len: int = 44) -> str:
    """주간실적 전 섹션 공통 표시명 formatter.
    원본 상품키/집계값은 절대 변경하지 않고 화면 표시명만 축약한다.
    """
    s = _v4467_compact_display_name(name)

    # 운영/광고 태그 제거
    s = re.sub(r"^\[M\]\s*", "", s, flags=re.I)
    s = re.sub(r"^★단독\s*", "", s)
    s = re.sub(r"^\[([^\]]+)\]\s*", r"\1 ", s)
    s = re.sub(r"\b특별혜택가\b\s*", "", s)
    s = re.sub(r"\b리미티드 에디션\b\s*", "", s)
    s = re.sub(r"\bNEW\b\s*", "", s, flags=re.I)
    s = re.sub(r"\s+", " ", s).strip()

    # 의미 기반 대표 축약
    aliases = [
        ("필립스 이지프로 S2883/00 전기면도기", "필립스 이지프로 전기면도기"),
        ("비에날씬 프로 BNR17", "비에날씬 프로 BNR17"),
        ("비에날씬 BNR17 다이어트 유산균 체지방감소 캡슐 3개월분", "비에날씬 BNR17"),
        ("락앤락 바로한끼 밥용기 LITE 3P 320ML", "락앤락 바로한끼 밥용기"),
        ("테팔 IH 매직핸즈 뉴이모션 티타늄2X 스텐 멀티 6P 세트", "테팔 IH 매직핸즈 6P 세트"),
        ("맛춤상회 특수부위 소 토시살 600g + 소 안창살 400g 총 1kg", "맛춤상회 소 토시살+안창살 1kg"),
        ("종근당건강 락토핏 생유산균 골드 120포 3통", "종근당건강 락토핏 생유산균 골드"),
        ("독일 보랄 날개없는 선풍기(리모컨형)", "보랄 날개없는 선풍기"),
        ("보랄 더 데일리 스탠드 에어서큘레이터 HNZ-ACF700M", "보랄 스탠드 에어서큘레이터"),
        ("독일 보랄 프리미엄 스탠드 3D 에어써큘팬(전자식)", "보랄 3D 스탠드 에어써큘팬"),
        ("보랄 프리미엄 스탠드 3D 에어써큘팬(전자식)", "보랄 3D 스탠드 에어써큘팬"),
        ("오아 에어쿨핸디맥스 휴대용 미니 급속 냉각 BLDC 핸디 손풍기", "오아 휴대용 냉각 손풍기"),
        ("필립스 남성그루밍 풀세트 여행용면도기 + 코털제거기", "필립스 남성그루밍 풀세트"),
        ("아디다스 컴뱃스포츠 반팔티셔츠 트레이닝 S23ATMTS1 5종 택1", "아디다스 컴뱃스포츠 반팔티셔츠"),
        ("다니엘크레뮤 프렌치린넨 100% 카라티셔츠 1종 DCTHMC0120N", "다니엘크레뮤 프렌치린넨 카라티"),
        ("브리츠 액티브 노이즈캔슬링 무선충전 블루투스 5.4 이어폰 BZ-EV7", "브리츠 노이즈캔슬링 블루투스 이어폰"),
        ("독일 보랄 보이는 에어프라이어 5L", "보랄 보이는 에어프라이어 5L"),
        ("1+1 초경량 3단 자동 우산 양산 겸용_튼튼한 접이식 미니 우산 암막 우양산", "1+1 초경량 3단 자동 암막 우양산"),
        ("하얀 겨울 따라 떠나는, 유람선+BIG5 관광+4대특식 제주도 3박 4일", "제주도 3박 4일 여행상품"),
    ]
    for src_name, dst_name in aliases:
        if src_name in s:
            return dst_name

    # 브랜드 + 핵심 상품군 + 중요한 규격 중심으로 축약
    s = re.sub(r"^(?:독일\s+)?보랄\s+더\s+데일리\s+", "보랄 ", s)
    s = re.sub(r"^(?:독일\s+)?보랄\s+프리미엄\s+", "보랄 ", s)
    s = re.sub(r"\b(?:전자식|기계식)\b", "", s)
    s = re.sub(r"\bHNZ-[A-Z0-9\-]+\b", "", s, flags=re.I)
    s = re.sub(r"\bBR-[A-Z0-9\-]+\b", "", s, flags=re.I)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\b[A-Z]{2,}[A-Z0-9\-]{5,}\b", "", s)  # 모델코드
    s = re.sub(r"\b블루투스\s*\d+(?:\.\d+)?\b", "블루투스", s)
    s = re.sub(r"\b1종\b", "", s)
    s = re.sub(r"\b\d+종\s*택\s*1\b", "", s)
    s = re.sub(r"\s+", " ", s).strip()

    # 모델번호/상태/증정/긴 옵션 제거
    s = re.sub(r"\s*/\s*[A-Z]{1,6}-?[A-Z0-9\-]+$", "", s)
    s = re.sub(r"\s*\((?:재고부족|소비기한|증정|퇴근 이후 판중)[^)]*\)", "", s)
    s = re.sub(r"\s*\+\s*(?:보조배터리|스타벅스 아메리카노|쇼핑백|증정).*?$", "", s)
    s = re.sub(r"\s*\([^)]{10,}\)", "", s)
    s = re.sub(r"\s+", " ", s).strip()

    # 중복 브랜드 제거
    words = s.split()
    if len(words) >= 2 and words[0] == words[1]:
        s = " ".join(words[1:])

    return s if len(s) <= max_len else s[:max_len].rstrip(" ,/_-") + "…"


def _weekly_cutoff_history(products_all: pd.DataFrame, week_end):
    """선택 주차 종료일까지의 이력만 반환. 미래 데이터 누수 방지."""
    if products_all is None or products_all.empty:
        return products_all.copy() if products_all is not None else pd.DataFrame()
    out = products_all.copy()
    dcol = "_date" if "_date" in out.columns else first_col(out, ["발송일", "발송일자", "날짜", "일자"])
    if dcol and pd.notna(pd.to_datetime(week_end, errors="coerce")):
        ds = pd.to_datetime(out[dcol], errors="coerce")
        out = out[ds.notna() & (ds <= pd.to_datetime(week_end))].copy()
    return out


def _weekly_current_core_rows(pw: pd.DataFrame):
    """핵심성과는 고유상품 합산이 아니라 선택 주차의 개별 편성 row 기준."""
    if pw is None or pw.empty or "주문금액" not in pw.columns:
        return pd.DataFrame()
    amt = pd.to_numeric(pw["주문금액"], errors="coerce").fillna(0)
    return pw[amt >= 5_000_000].copy()


def _validate_weekly_report_text(report: str) -> list[str]:
    """주간 리포트 출력 이상징후 검증. 모든 연도/주차 공통."""
    issues = []
    s = str(report or "")
    bad_tokens = ["\\1", "\\ >", "의 > %", " : > 에서", "• > "]
    for token in bad_tokens:
        if token in s:
            issues.append(f"비정상 토큰: {token}")
    if re.search(r"(?:남성|여성)\d{4}\s*>\s*회", s):
        issues.append("타겟 운영횟수 값 누락")
    if re.search(r"시간대별 편성 조건 검증\s*:\s*최근\s+\d+주\s+중\s+\d+주에서\s*>\s*SPM", s):
        issues.append("시간대 값 누락")
    return issues

def _weekly_selected_month(pw: pd.DataFrame, week_end=None):
    """선택 주차 기준 월. today()를 fallback으로 사용하지 않음."""
    for c in ["_date", "발송일", "발송일자", "날짜", "일자"]:
        if c in pw.columns:
            d = pd.to_datetime(pw[c], errors="coerce").dropna()
            if not d.empty:
                return int(d.max().month)
    d = pd.to_datetime(week_end, errors="coerce")
    return int(d.month) if pd.notna(d) else None


def _weekly_normalize_operation_labels(df: pd.DataFrame):
    """상품구분 컬럼이 여러 이름/표기일 때 하나의 Series로 정규화."""
    if df is None or df.empty:
        return None
    candidates = ["상품구분", "신규구분", "운영구분", "편성구분", "구분", "재편성"]
    for c in candidates:
        if c in df.columns:
            vals = df[c].fillna("").astype(str).str.strip()
            if vals.str.contains("신규|유사신규|재편성", regex=True, na=False).any():
                return vals
    # 이름이 달라도 실제 값으로 탐색
    for c in df.columns:
        try:
            vals = df[c].fillna("").astype(str).str.strip()
            if vals.str.contains("신규|유사신규|재편성", regex=True, na=False).any():
                return vals
        except Exception:
            continue
    return None


def _weekly_operation_masks(labels: pd.Series):
    """신규·유사신규 / 재편성 배타 분류."""
    labels = labels.fillna("").astype(str).str.strip()
    rerun = labels.str.contains("재편성", na=False)
    new = labels.str.contains("신규|유사신규", regex=True, na=False) & ~rerun
    return new, rerun


def _operation_similar_target_mask(labels: pd.Series) -> pd.Series:
    """유사신규와 새 원본 구분값 '신규(타겟)'을 같은 편성 항목으로 집계합니다."""
    return labels.fillna("").astype(str).str.contains(
        r"유사신규|신규\s*[（(]\s*타겟\s*[）)]", regex=True, na=False
    )


def _weekly_operation_mix(df: pd.DataFrame) -> dict:
    """주간·월간 전체 편성건수 기준 재편성/유사신규·신규(타겟)/신규 구성비."""
    total = int(len(df)) if df is not None else 0
    result = {
        "total": total,
        "재편성": {"count": 0, "share": 0.0},
        "유사신규": {"count": 0, "share": 0.0},
        "신규": {"count": 0, "share": 0.0},
        "미분류": 0,
    }
    if df is None or df.empty:
        return result

    labels = _weekly_normalize_operation_labels(df)
    if labels is None:
        result["미분류"] = total
        return result

    labels = labels.reindex(df.index).fillna("").astype(str).str.strip()
    rerun_mask = labels.str.contains("재편성", na=False)
    similar_mask = _operation_similar_target_mask(labels) & ~rerun_mask
    new_mask = labels.str.contains("신규", na=False) & ~similar_mask & ~rerun_mask

    masks = {
        "재편성": rerun_mask,
        "유사신규": similar_mask,
        "신규": new_mask,
    }
    classified = pd.Series(False, index=df.index)
    for name, mask in masks.items():
        count = int(mask.sum())
        result[name] = {
            "count": count,
            "share": (count / total) if total else 0.0,
        }
        classified = classified | mask
    result["미분류"] = int((~classified).sum())
    return result

def _weekly_period_bounds(year: int | None, week: str | None, df: pd.DataFrame):
    """주차 라벨(예: 0810주차)을 우선 사용해 7일 범위를 반환합니다."""
    if year is not None and week is not None:
        m = re.search(r"(\d{4})", str(week))
        if m:
            mmdd = m.group(1)
            start = pd.to_datetime(f"{int(year):04d}{mmdd}", format="%Y%m%d", errors="coerce")
            if pd.notna(start):
                return start.normalize(), (start + pd.Timedelta(days=6)).normalize()

    if df is not None and not df.empty and "_date" in df.columns:
        dates = pd.to_datetime(df["_date"], errors="coerce").dropna()
        if not dates.empty:
            return dates.min().normalize(), dates.max().normalize()
    return pd.NaT, pd.NaT


def _weekly_mms_share_stats(
    df: pd.DataFrame,
    overall_performance: pd.DataFrame | None = None,
    year: int | None = None,
    week: str | None = None,
) -> dict:
    """'전체실적' 탭을 분모로 선택 주차 MMS 주문금액 비중을 계산합니다.

    전체실적 탭이 없거나 해당 주차 데이터가 없으면 임의로 100% 처리하지 않습니다.
    """
    result = {
        "amount": 0.0,
        "total_amount": 0.0,
        "amount_share": None,
        "available": False,
    }
    if df is None or df.empty:
        return result

    amount_series = (
        pd.to_numeric(
            df["주문금액"].astype(str).str.replace(",", "", regex=False),
            errors="coerce",
        ).fillna(0)
        if "주문금액" in df.columns
        else pd.Series(0.0, index=df.index)
    )
    # 주간실적의 다른 KPI/그래프와 동일하게 선택 주차에 포함된 모든 발송행을 사용합니다.
    # 과거에는 여기서 RCS/캐러셀 표기를 다시 제외해 상단 주문금액 카드와 금액이 달라질 수 있었습니다.
    mms_amount = float(amount_series.sum())
    result["amount"] = mms_amount

    if overall_performance is None or overall_performance.empty or "_date" not in overall_performance.columns:
        return result

    start_date, end_date = _weekly_period_bounds(year, week, df)
    if pd.isna(start_date) or pd.isna(end_date):
        return result

    overall = overall_performance.copy()
    overall_dates = pd.to_datetime(overall["_date"], errors="coerce").dt.normalize()
    mask = overall_dates.between(start_date, end_date, inclusive="both")
    if not mask.any():
        return result

    total_amount = float(pd.to_numeric(overall.loc[mask, "주문금액"], errors="coerce").fillna(0).sum())
    result["total_amount"] = total_amount
    if total_amount > 0:
        result["amount_share"] = mms_amount / total_amount
        result["available"] = True
    return result


def _weekly_mms_share_stats_range(
    df: pd.DataFrame,
    overall_performance: pd.DataFrame | None,
    start_date,
    end_date,
) -> dict:
    """선택한 주간 내 세부 기간을 분모·분자에 동일하게 적용해 MMS 실적 비중을 계산합니다."""
    result = {
        "amount": 0.0,
        "total_amount": 0.0,
        "amount_share": None,
        "available": False,
    }
    if df is None or df.empty:
        return result

    amount_series = (
        pd.to_numeric(df["주문금액"].astype(str).str.replace(",", "", regex=False), errors="coerce").fillna(0)
        if "주문금액" in df.columns
        else pd.Series(0.0, index=df.index)
    )
    result["amount"] = float(amount_series.sum())

    if overall_performance is None or overall_performance.empty or "_date" not in overall_performance.columns:
        return result
    start_ts = pd.Timestamp(start_date).normalize()
    end_ts = pd.Timestamp(end_date).normalize()
    overall_dates = pd.to_datetime(overall_performance["_date"], errors="coerce").dt.normalize()
    mask = overall_dates.notna() & overall_dates.between(start_ts, end_ts, inclusive="both")
    total_amount = float(
        pd.to_numeric(overall_performance.loc[mask, "주문금액"], errors="coerce").fillna(0).sum()
    )
    result["total_amount"] = total_amount
    if total_amount > 0:
        result["amount_share"] = result["amount"] / total_amount
        result["available"] = True
    return result


def _weekly_category_col(df: pd.DataFrame):
    if df is None or not hasattr(df, "columns"):
        return None
    return first_col(df, ["대카", "대카테고리", "카테고리"])


def _weekly_product_col(df: pd.DataFrame):
    if df is None or not hasattr(df, "columns"):
        return None
    return first_col(df, ["상품명", "MMS 상품명", "상품"])


def _weekly_recommendation_product_key(line: str, products_all: pd.DataFrame):
    """추천 문장에서 원본 상품명을 찾아 집계용 product key 반환.
    표시명만으로 서로 다른 모델을 병합하지 않음.
    """
    s = str(line or "")
    pcol = _weekly_product_col(products_all)
    if not pcol or products_all is None or products_all.empty:
        return None
    names = products_all[pcol].dropna().astype(str).drop_duplicates().tolist()
    # 긴 이름 우선 매칭
    for name in sorted(names, key=len, reverse=True):
        display = _weekly_short_display_name(name)
        if name in s or (display and display in s):
            return _weekly_normalize_product_key(name)
    return None


def validate_weekly_output_quality(report: str) -> list[str]:
    """주간실적 결과 문자열 품질 회귀검증."""
    s = str(report or "")
    issues = []

    checks = {
        "이중 쉼표": r",,",
        "잘린 제목": r"•\s+[^\n:]{1,80}…\s*:",
        "문장형 제목": r"•\s+[^:\n]{10,}(?:은|는)\s+과거\s+\d+회[^:\n]*:",
        "상품 타겟 적합도": r"상품\s+타겟\s+적합도",
        "조사 오류": r"(?:백만원|천만원)로\s+[0-9.]+배",
        "중복 추천": r"차주 재편성 우선 후보.*차주 재편성 우선 후보",
        "과도한 병합": r"\s/\s.*\s/\s",
        "파괴 토큰": r"(?:의\s*>\s*%|(?:남성|여성)\d{4}\s*>\s*회|•\s*>)",
        "기계적 의사결정 prefix": r"(?m)^(?:재편성|조건 개선 후 재TEST|교체|신규·유사신규 발굴)\s*:\s*•",
        "구형 교체 근거": r"300만원 이상 달성 이력이 없지만.+카테고리는 금주 전체 주문금액",
        "과도한 상품명 모델코드": r"(?m)^•.*(?:HNZ-|BDC-|BR-)[A-Z0-9\-]+",
        "금주편성-미편성 모순": r"금주 .*?(?:누적|기록).*?/.*?미편성 상태",
        "타겟 반복성과 오분류": r"타겟 적합도\s*:.*최근 \d+회.*SEG.*(?!평균|반면)",
        "nan 타겟": r"\bnan(?:에서|\s|$)",
        "비문 유지했고했습니다": r"유지했고했습니다",
        "비문 확인검토": r"확인\s*검토",
        "상품 타겟 적합도": r"상품\s+타겟\s+적합도",
        "비시즌 여름추천": r"(?:0?[1-5]월|0?9월|10월|11월|12월).*(?:여름|폭염|장마|냉방|우양산|보양식)",
        "요약 방향 모순": r"편성건수\s+\d+건\(\+[^)]*\).*발송횟수·편성건수 감소",
        "잘못된 타겟 결측": r"(?:상품 운영|타겟 적합도).*\bnan\b",
    }
    for name, pat in checks.items():
        if re.search(pat, s):
            issues.append(name)
    return issues


def _build_weekly_safe_fallback(week, year, pw, sw) -> str:
    """주간 엔진 예외 발생 시 화면 전체가 죽지 않도록 최소 안전 리포트 생성."""
    try:
        send_count = 0
        order_count = 0
        qty = 0
        amount = 0.0
        clicks = 0.0

        if sw is not None and not sw.empty:
            scol = first_col(sw, ["발송건수", "발송성공", "성공건수"])
            ccol = first_col(sw, ["클릭수", "클릭"])
            if scol:
                send_count = float(pd.to_numeric(sw[scol], errors="coerce").fillna(0).sum())
            if ccol:
                clicks = float(pd.to_numeric(sw[ccol], errors="coerce").fillna(0).sum())
            if "주문건수" in sw.columns:
                order_count = float(pd.to_numeric(sw["주문건수"], errors="coerce").fillna(0).sum())
            if "주문수량" in sw.columns:
                qty = float(pd.to_numeric(sw["주문수량"], errors="coerce").fillna(0).sum())
            if "주문금액" in sw.columns:
                amount = float(pd.to_numeric(sw["주문금액"], errors="coerce").fillna(0).sum())

        if amount == 0 and pw is not None and not pw.empty and "주문금액" in pw.columns:
            amount = float(pd.to_numeric(pw["주문금액"], errors="coerce").fillna(0).sum())

        pcol = _weekly_product_col(pw)
        unique_products = int(pw[pcol].nunique()) if pcol and pw is not None and not pw.empty else 0
        ctr = clicks / send_count if send_count else 0
        cvr = order_count / clicks if clicks else 0
        aov = amount / order_count if order_count else 0
        spm = amount / send_count if send_count else 0

        summary = [
            f"• 발송횟수 {_unique_send_count(sw):,}회 / 편성건수 {len(pw) if pw is not None else 0:,}건 / 고유상품 {unique_products:,}개 / 발송건수 {int(send_count):,}건 운영",
            f"• 주문건수 {int(order_count):,}건 / 주문수량 {int(qty):,}건 / 주문금액 {compact_money(amount)} 기록",
            f"• CTR {ctr*100:.1f}% / CVR {cvr*100:.1f}% / 객단가 {int(aov):,}원 / SPM {spm:.1f} 기록",
            ": 상세 인사이트 생성 중 일부 데이터 조건을 확인하지 못해 기본 실적 기준으로 표시",
        ]
        return "\n\n".join([
            _weekly_section_join("■ 주간 실적 요약", summary),
            _weekly_section_join("■ 상품 운영 시사점", [
                "• 상품 성과 점검 : 현재 주차 상품별 실적을 기준으로 핵심·저성과 상품 확인 필요"
            ]),
            _weekly_section_join("■ 편성 운영 시사점", [
                "• 편성 조건 점검 : 타겟·SEG·카테고리·요일·시간대별 데이터 조건 확인 필요"
            ]),
            _weekly_section_join("■ 차주 운영 제안", [
                "• 데이터 검증 후 재분석 : 누락·형식 오류 여부 확인 후 자동 인사이트 재생성 필요"
            ]),
        ])
    except Exception:
        # fallback 자체도 실패하면 절대 예외를 다시 올리지 않음
        return (
            "■ 주간 실적 요약\n"
            "• 선택 주차 데이터 확인 필요\n"
            "■ 상품 운영 시사점\n"
            "• 데이터 형식 확인 필요\n"
            "■ 편성 운영 시사점\n"
            "• 데이터 형식 확인 필요\n"
            "■ 차주 운영 제안\n"
            "• 데이터 정합성 확인 후 재분석 필요"
        )


def _safe_weekly_quality_check(report: str) -> list[str]:
    """검증 함수 자체의 예외가 앱을 중단시키지 않도록 통합 보호."""
    issues = []
    try:
        issues.extend(_validate_weekly_report_text(report))
    except Exception as e:
        issues.append(f"기본 검증 오류: {type(e).__name__}")
    try:
        issues.extend(validate_weekly_output_quality(report))
    except Exception as e:
        issues.append(f"품질 검증 오류: {type(e).__name__}")
    # 순서 유지 중복 제거
    return list(dict.fromkeys(issues))



# =============================================================================
# V4.5.0 STEP 1 — V6 FEATURE ENGINE / PRIOR-YEAR LEARNING / ACTION PLAN
# - 기존 화면·집계·일일/주간 출력 경로 유지
# - 선택 주차 종료일 이후 데이터 차단
# - 전년도 동일 시즌은 선택 주차 기준 ±21일 범위만 학습
# - 근거가 부족한 경우 전년도 인사이트를 생성하지 않음
# =============================================================================

_V6_ATTRIBUTE_KEYWORDS = {
    "냉방가전": ["BLDC", "스탠드", "리모컨", "저소음", "써큘", "서큘", "날개없는"],
    "우양산": ["초경량", "암막", "자동개폐", "3단", "5단", "UV", "자외선"],
    "패션": ["냉감", "메쉬", "흡한속건", "홈웨어", "반팔", "기능성"],
    "식품": ["간편식", "냉동", "손질", "대용량", "개별포장", "국내산"],
    "생활": ["대용량", "리필", "구성", "증정", "무향", "항균"],
}


def _v6_product_key(name: str) -> str:
    """표시명과 무관한 보수적 상품 매칭 키."""
    s = str(name or "").lower()
    s = re.sub(r"\[[^\]]*\]", " ", s)
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"[^0-9a-z가-힣]+", "", s)
    return s


def _v6_price_band(price: float) -> str:
    p = _v4464_num(price)
    if p <= 0:
        return "정보 없음"
    if p < 10_000:
        return "1만원 미만"
    if p < 30_000:
        return "1~3만원대"
    if p < 50_000:
        return "3~5만원대"
    if p < 100_000:
        return "5~10만원대"
    return "10만원 이상"


def _v6_extract_attributes(product_name: str) -> list[str]:
    name = str(product_name or "")
    found = []
    for keywords in _V6_ATTRIBUTE_KEYWORDS.values():
        for keyword in keywords:
            if keyword.lower() in name.lower() and keyword not in found:
                found.append(keyword)
    return found[:4]


def _v6_same_season_prior_year(products_all: pd.DataFrame, week_end, window_days: int = 21) -> pd.DataFrame:
    """선택 주차와 전년도 동일 시즌(±window_days) 데이터."""
    if products_all is None or products_all.empty or pd.isna(week_end) or "_date" not in products_all.columns:
        return pd.DataFrame()
    dates = pd.to_datetime(products_all["_date"], errors="coerce")
    center = pd.Timestamp(week_end) - pd.DateOffset(years=1)
    start = center - pd.Timedelta(days=window_days)
    end = center + pd.Timedelta(days=window_days)
    return products_all[dates.notna() & dates.between(start, end, inclusive="both")].copy()


def _v6_target_text(row: pd.Series) -> str:
    vals = []
    for col in ["성별", "연령"]:
        value = clean_identifier_value(row.get(col, ""))
        if value:
            vals.append(value)
    return "".join(vals)


def build_v6_feature_engine(pw: pd.DataFrame, products_all: pd.DataFrame, week_end) -> pd.DataFrame:
    """이번 주 + 올해 누적 + 전년도 동일 시즌을 상품 단위 Feature로 변환."""
    if pw is None or pw.empty or "상품명" not in pw.columns:
        return pd.DataFrame()

    hist = _weekly_cutoff_history(products_all, week_end)
    prior_year = _v6_same_season_prior_year(hist, week_end)
    sale_col = first_col(hist, ["멤버십혜택가", "멤버십 혜택가", "행사가", "판매가", "혜택가"])

    rows = []
    for product_name, current in pw.groupby("상품명", dropna=False):
        name = str(product_name).strip()
        key = _v6_product_key(name)
        if not key:
            continue
        amount_values = pd.to_numeric(current["주문금액"], errors="coerce").fillna(0)
        current_amount = float(amount_values.sum())
        current_max = float(amount_values.max()) if len(amount_values) else 0

        all_keys = hist["상품명"].astype(str).map(_v6_product_key)
        cumulative = hist[all_keys.eq(key)].copy()
        cumulative_amount = pd.to_numeric(cumulative.get("주문금액", 0), errors="coerce").fillna(0)

        py = pd.DataFrame()
        if not prior_year.empty and "상품명" in prior_year.columns:
            py_keys = prior_year["상품명"].astype(str).map(_v6_product_key)
            py = prior_year[py_keys.eq(key)].copy()
        py_amount = pd.to_numeric(py.get("주문금액", pd.Series(dtype=float)), errors="coerce").fillna(0)

        current_price = 0.0
        cumulative_price_min = 0.0
        if sale_col and sale_col in current.columns:
            cp = pd.to_numeric(current[sale_col], errors="coerce").dropna()
            current_price = float(cp.iloc[-1]) if not cp.empty else 0.0
        if sale_col and sale_col in cumulative.columns:
            hp = pd.to_numeric(cumulative[sale_col], errors="coerce").dropna()
            cumulative_price_min = float(hp.min()) if not hp.empty else 0.0

        current_target = ""
        if not current.empty:
            target_amount = current.assign(_amt=amount_values).sort_values("_amt", ascending=False)
            current_target = _v6_target_text(target_amount.iloc[0])

        yoy_rate = None
        if not py_amount.empty and float(py_amount.sum()) > 0:
            yoy_rate = (current_amount - float(py_amount.sum())) / abs(float(py_amount.sum()))

        repeat_count = int(len(cumulative))
        cv = coefficient_of_variation(cumulative_amount) if repeat_count >= 2 else 0.0
        if current_max >= 5_000_000:
            grade = "핵심 상품"
        elif current_max >= 3_000_000:
            grade = "우수 상품"
        elif current_max >= 2_000_000:
            grade = "안정 상품"
        elif current_max >= 1_000_000:
            grade = "관찰 상품"
        else:
            grade = "부진 상품"

        if repeat_count >= 5 and cv <= 0.45 and float((cumulative_amount >= 3_000_000).mean()) >= 0.6:
            lifecycle = "핵심"
        elif repeat_count >= 3 and current_max >= 3_000_000:
            lifecycle = "성장"
        elif repeat_count >= 2:
            lifecycle = "검증"
        else:
            lifecycle = "신규"

        rows.append({
            "상품명": name,
            "상품키": key,
            "금주주문금액": current_amount,
            "금주최고매출": current_max,
            "등급": grade,
            "누적운영횟수": repeat_count,
            "누적평균매출": float(cumulative_amount.mean()) if repeat_count else 0.0,
            "누적최고매출": float(cumulative_amount.max()) if repeat_count else 0.0,
            "300만원이상횟수": int((cumulative_amount >= 3_000_000).sum()),
            "500만원이상횟수": int((cumulative_amount >= 5_000_000).sum()),
            "운영안정성": "높음" if repeat_count >= 3 and cv <= 0.45 else ("보통" if repeat_count >= 2 else "참고"),
            "생애주기": lifecycle,
            "현재혜택가": current_price,
            "가격대": _v6_price_band(current_price),
            "누적최저혜택가": cumulative_price_min,
            "최적타겟": current_target,
            "주요속성": _v6_extract_attributes(name),
            "전년동일시즌운영횟수": int(len(py)),
            "전년동일시즌매출": float(py_amount.sum()) if len(py_amount) else 0.0,
            "전년동일시즌평균매출": float(py_amount.mean()) if len(py_amount) else 0.0,
            "전년대비증감률": yoy_rate,
        })

    return pd.DataFrame(rows).sort_values("금주주문금액", ascending=False).reset_index(drop=True)


def build_v6_prior_year_insights(features: pd.DataFrame) -> tuple[list[str], list[str]]:
    """전년도 근거가 실제 존재하는 상품만 상품/편성 인사이트 생성."""
    product_lines, operation_lines = [], []
    if features is None or features.empty:
        return product_lines, operation_lines

    comparable = features[features["전년동일시즌운영횟수"] > 0].copy()
    if comparable.empty:
        return product_lines, operation_lines

    comparable = comparable.sort_values("금주주문금액", ascending=False)
    for _, row in comparable.head(2).iterrows():
        py = float(row["전년동일시즌매출"])
        cur = float(row["금주주문금액"])
        rate = row["전년대비증감률"]
        direction = f"전년 동일 시즌 대비 {rate*100:+.1f}%" if pd.notna(rate) else "전년 동일 시즌과 비교 가능"
        attrs = "·".join(row["주요속성"]) if row["주요속성"] else "상품 구성"
        product_lines.append(
            f"• {_weekly_short_display_name(row['상품명'])} 전년 동일 시즌 {compact_money(py)} 대비 금주 {compact_money(cur)}로 {direction} 기록 > "
            f"{row['가격대']}·{attrs} 조건의 반복 성과를 기준으로 시즌 종료 전 재편성 우선순위 판단"
        )

    bands = comparable.groupby("가격대", dropna=False).agg(
        상품수=("상품명", "nunique"),
        금주매출=("금주주문금액", "sum"),
        전년매출=("전년동일시즌매출", "sum"),
    ).reset_index()
    bands = bands[(bands["가격대"] != "정보 없음") & (bands["상품수"] >= 1)]
    if not bands.empty:
        top = bands.sort_values("금주매출", ascending=False).iloc[0]
        operation_lines.append(
            f"• 전년도 동일 시즌 비교 상품은 {top['가격대']}에서 금주 {compact_money(top['금주매출'])}, 전년 {compact_money(top['전년매출'])} 기록 > "
            "시즌 상품 소싱 시 실제 반복 성과가 확인된 가격대를 우선 적용하고 상품별 기능·타겟 조건을 함께 검증"
        )
    return product_lines, operation_lines


def build_v6_action_plan(features: pd.DataFrame) -> list[str]:
    """Feature 근거 기반 차주 실행 항목. 기존 추천을 대체하지 않고 보강."""
    actions = []
    if features is None or features.empty:
        return actions

    core = features[(features["금주최고매출"] >= 5_000_000) & (features["운영안정성"].isin(["높음", "보통"]))]
    if not core.empty:
        names = "·".join(_weekly_short_display_name(x) for x in core.head(3)["상품명"])
        actions.append(f"• 핵심상품 재편성 확대 : {names} 중심 우선 편성 유지 > 고성과 타겟 재현 후 미발송 SEG 순차 확대 TEST")

    new_core = features[(features["생애주기"].isin(["신규", "검증"])) & (features["금주최고매출"] >= 3_000_000)]
    if not new_core.empty:
        names = "·".join(_weekly_short_display_name(x) for x in new_core.head(3)["상품명"])
        actions.append(f"• 신규 핵심상품 검증 확대 : {names} 추가 검증 > 동일 타겟 1회 재현 후 유사 타겟·SEG 확대")

    poor = features[(features["금주최고매출"] < 1_000_000) & (features["누적운영횟수"] >= 2)]
    if not poor.empty:
        names = "·".join(_weekly_short_display_name(x) for x in poor.head(3)["상품명"])
        actions.append(
            f"• 저성과 상품 교체 : {names} 등 반복 운영 대비 성과가 제한적인 상품은 "
            "편성 우선순위를 조정하고 동일 카테고리 내 검증 상품으로 교체 검토"
        )

    comparable = features[features["전년동일시즌운영횟수"] > 0]
    if not comparable.empty:
        best = comparable.sort_values("금주주문금액", ascending=False).iloc[0]
        attrs = "·".join(best["주요속성"]) if best["주요속성"] else "주요 구성"
        actions.append(
            f"• 시즌 상품 선제 확보 : 전년 동일 시즌 반복 성과 상품의 {best['가격대']}·{attrs} 조건 활용 > "
            "동일 가격대와 핵심 기능을 갖춘 신규·유사신규 상품 우선 발굴 및 TEST"
        )
    return actions


def _weekly_report_semantic_name(name: str) -> str:
    """주간 보고서 전용 의미 기반 상품명 축약. 집계키/원본 상품명은 변경하지 않음."""
    raw = str(name or "").strip()
    low = raw.lower()

    # 보고서에서 반복 노출되는 상품은 사람이 읽는 핵심명으로 축약
    rules = [
        (("밤켈" in raw and "쿨트백" in raw), "밤켈 쿨트백 3종" if "3종" in raw else "밤켈 쿨트백"),
        (("영주" in raw and "한우" in raw), "농협 영주한우 모듬한판"),
        (("필립스" in raw and ("s5000" in low or "s5466" in low)), "필립스 S5000"),
        (("보랄" in raw and "날개없는" in raw and "선풍기" in raw), "보랄 날개없는 선풍기"),
        (("옥주부" in raw and "돈까스" in raw), "옥주부 돈까스"),
        (("케라시스" in raw), "케라시스"),
        (("미니브" in raw and "민트라온" in raw), "미니브 여행 패키지"),
        (("양갈비" in raw), "양갈비"),
        (("불스원" in raw), "불스원"),
        (("깨끗한나라" in raw and ("롤" in raw or "화장지" in raw)), "깨끗한나라 화장지"),
        (("햇반" in raw and "윤기가득" in raw), "CJ 햇반 윤기가득쌀밥 36개" if "36" in raw else "CJ 햇반 윤기가득쌀밥"),
        (("브리츠" in raw and ("노이즈" in raw or "bz-ev7" in low)), "브리츠 노이즈캔슬링 이어폰"),
        (("나이키" in raw and "드라이핏" in raw), "나이키 드라이핏 세트"),
        (("비에날씬" in raw), "비에날씬 BNR17" if "bnr17" in low else "비에날씬"),
        (("오쏘몰" in raw), "오쏘몰 이뮨"),
    ]
    for matched, label in rules:
        if matched:
            return label

    s = _weekly_short_display_name(raw, max_len=80)
    # 광고/구성 문구와 모델코드 등 보고서 판단에 불필요한 정보 제거
    s = re.sub(r"^(?:\[M\]\s*)+", "", s, flags=re.I)
    s = re.sub(r"^(?:\(세트상품\)|세트상품)\s*", "", s, flags=re.I)
    s = re.sub(r"\b(?:최신상|공식굿즈|단품|쇼라\s*단독\s*특가)\b", "", s)
    s = re.sub(r"\s*/\s*총\s*[^,·]+", "", s)
    s = re.sub(r"\s*\([^)]{8,}\)", "", s)
    s = re.sub(r"\b(?:Shave\s*)?S?\d{4,}/\d{2}\b", "", s, flags=re.I)
    s = re.sub(r"\s+", " ", s).strip(" ,/_-")

    # 기계적인 '…' 절단 대신 단어 단위로 짧게 유지
    if len(s) > 34:
        tokens = s.split()
        kept = []
        for token in tokens:
            candidate = " ".join(kept + [token])
            if kept and len(candidate) > 32:
                break
            kept.append(token)
        if kept:
            s = " ".join(kept)
    return s or raw


def _weekly_high_price_mix_names(pw: pd.DataFrame, prev_pw: pd.DataFrame) -> list[str]:
    """객단가 상승 해석용: 전주 대비 고가상품 매출 비중 확대가 실제 확인될 때 대표 상품명 반환."""
    if pw is None or pw.empty or prev_pw is None or prev_pw.empty:
        return []
    price_col = first_col(pw, ["멤버십혜택가", "멤버십 혜택가", "행사가", "혜택가", "판매가"])
    prev_price_col = first_col(prev_pw, ["멤버십혜택가", "멤버십 혜택가", "행사가", "혜택가", "판매가"])
    if not price_col or not prev_price_col or "주문금액" not in pw.columns or "주문금액" not in prev_pw.columns:
        return []

    cur_price = pd.to_numeric(pw[price_col], errors="coerce")
    pre_price = pd.to_numeric(prev_pw[prev_price_col], errors="coerce")
    combined = pd.concat([cur_price, pre_price], ignore_index=True).dropna()
    combined = combined[combined > 0]
    if combined.empty:
        return []
    threshold = float(combined.quantile(0.60))
    if threshold <= 0:
        return []

    cur_amt = pd.to_numeric(pw["주문금액"], errors="coerce").fillna(0)
    pre_amt = pd.to_numeric(prev_pw["주문금액"], errors="coerce").fillna(0)
    cur_total = float(cur_amt.sum())
    pre_total = float(pre_amt.sum())
    if cur_total <= 0 or pre_total <= 0:
        return []

    cur_share = float(cur_amt[cur_price.fillna(0) >= threshold].sum()) / cur_total
    pre_share = float(pre_amt[pre_price.fillna(0) >= threshold].sum()) / pre_total
    if cur_share < pre_share + 0.05:
        return []

    pcol = _weekly_product_col(pw)
    if not pcol:
        return []
    temp = pw.copy()
    temp["_price_rpt"] = cur_price.fillna(0)
    temp["_amt_rpt"] = cur_amt
    temp = temp[temp["_price_rpt"] >= threshold]
    if temp.empty:
        return []
    top = temp.groupby(pcol, as_index=False)["_amt_rpt"].sum().sort_values("_amt_rpt", ascending=False)
    return [_weekly_report_semantic_name(x) for x in top[pcol].astype(str).head(3)]


def _weekly_build_summary_interpretation(
    *, pw: pd.DataFrame, prev_pw: pd.DataFrame,
    send_runs: int, prev_send_runs: int,
    send_count: float, prev_send_count: float,
    order_count: float, prev_order_count: float,
    qty: float, prev_qty: float,
    amount: float, prev_amount: float,
    ctr: float, prev_ctr: float,
    cvr: float, prev_cvr: float,
    aov: float, prev_aov: float,
    spm: float, prev_spm: float,
) -> str:
    """주간 실적 요약 3줄 아래에 붙는 '수치 변화 + 원인 해석' 한 줄. 액션 문구는 넣지 않음."""
    def delta(cur, prev):
        return (cur - prev) / abs(prev) if prev else 0.0

    send_d = delta(send_count, prev_send_count)
    order_d = delta(order_count, prev_order_count)
    qty_d = delta(qty, prev_qty)
    amount_d = delta(amount, prev_amount)
    ctr_d = ctr - prev_ctr
    cvr_d = cvr - prev_cvr
    aov_d = delta(aov, prev_aov)
    spm_d = delta(spm, prev_spm)
    run_d = delta(send_runs, prev_send_runs)

    scale_down = run_d < -0.02 or send_d < -0.02
    all_eff_up = order_d > 0.02 and amount_d > 0.02 and ctr_d > 0 and cvr_d > 0 and spm_d > 0.02
    if scale_down and all_eff_up:
        return ": 발송횟수·발송건수 감소에도 주문건수·주문금액 및 CTR·CVR·SPM이 모두 개선되며 전주 대비 높은 발송 효율 기록"

    # 주문/매출 감소 + 객단가 상승은 고가상품 믹스 확대 여부를 실제 데이터로 한 번 더 확인
    if order_d < -0.03 and amount_d < -0.03 and aov_d > 0.05:
        names = _weekly_high_price_mix_names(pw, prev_pw)
        if names:
            return f": 주문건수와 주문금액은 감소했으나 {'·'.join(names)} 등 고가 상품 판매 비중 확대 영향으로 객단가 상승"
        return ": 주문건수와 주문금액은 감소했으나 고단가 상품 중심의 매출 구성 영향으로 객단가 상승"

    if abs(order_d) <= 0.05 and abs(qty_d) <= 0.05 and aov_d < -0.03 and amount_d < -0.03 and spm_d < -0.03:
        return ": 주문건수·주문수량은 전주 수준을 유지했으나 객단가 하락으로 주문금액과 SPM 동반 감소"

    if order_d > 0.02 and amount_d > 0.02 and ctr_d >= 0 and cvr_d >= 0 and spm_d > 0.02:
        return ": 주문건수·주문금액 및 CTR·CVR·SPM이 함께 개선되며 전주 대비 매출과 발송 효율 상승"

    if amount_d < -0.03 and spm_d < -0.03:
        if order_d < -0.03:
            return ": 주문건수 감소 영향으로 주문금액과 SPM이 동반 하락하며 전주 대비 매출 및 발송 효율 둔화"
        if aov_d < -0.03:
            return ": 객단가 하락 영향으로 주문금액과 SPM이 동반 감소하며 전주 대비 매출 효율 둔화"
        return ": 주문금액과 SPM이 함께 감소하며 전주 대비 매출 및 발송 효율 둔화"

    if amount_d > 0.03 and spm_d < -0.03:
        return ": 주문금액은 증가했으나 발송량 증가폭이 더 크게 나타나며 SPM은 전주 대비 하락"

    if amount_d < -0.03 and spm_d > 0.03:
        return ": 주문금액은 감소했으나 발송 규모 축소폭이 더 크게 나타나며 SPM은 전주 대비 개선"

    if aov_d > 0.05 and order_d < 0:
        return ": 주문건수는 감소했으나 고단가 상품 중심 매출 구성으로 객단가가 상승하며 주문금액 감소폭 일부 방어"

    return ": 주요 지표의 증감이 혼재한 가운데 상품·타겟별 매출 기여도 차이가 확대된 흐름"


def _weekly_best_target_spm(sw: pd.DataFrame):
    if sw is None or sw.empty or not {"성별", "연령"}.issubset(sw.columns):
        return None
    try:
        g = grouped_send_table(sw, ["성별", "연령"])
        if g is None or g.empty or "SPM" not in g.columns:
            return None
        r = g.loc[pd.to_numeric(g["SPM"], errors="coerce").idxmax()]
        label = f"{clean_identifier_value(r.get('성별',''))}{clean_identifier_value(r.get('연령',''))}"
        return {"label": label, "spm": float(r.get("SPM", 0) or 0)} if label else None
    except Exception:
        return None


def _weekly_target_expansion_line(pw: pd.DataFrame, products_all: pd.DataFrame, week_end, best_target=None) -> str:
    """차주 ②에는 실제 타겟 차이가 확인된 상품만 우선 사용."""
    if pw is not None and not pw.empty and "상품명" in pw.columns:
        wk = pw.groupby("상품명", as_index=False)["주문금액"].sum().sort_values("주문금액", ascending=False)
        for _, row in wk.iterrows():
            pname = str(row["상품명"])
            try:
                analysis = _product_target_strength_analysis(pname, products_all, week_end)
            except Exception:
                analysis = None
            if not analysis or analysis.get("type") != "ok":
                continue
            age = analysis.get("age_strength")
            if age:
                a, b, _ = age
                at = f"{clean_identifier_value(a.get('성별',''))}{clean_identifier_value(a.get('연령',''))}"
                bt = f"{clean_identifier_value(b.get('성별',''))}{clean_identifier_value(b.get('연령',''))}"
                if at and bt:
                    return (
                        f"• {_weekly_report_semantic_name(pname)} {at} 평균 {compact_money(a['평균매출'])} / "
                        f"{bt} 평균 {compact_money(b['평균매출'])} → {at} 우선 편성 및 미발송 SEG 순차 TEST"
                    )
            gender = analysis.get("gender_strength")
            if gender:
                a, b, _ = gender
                ag = clean_identifier_value(a.get("성별", ""))
                bg = clean_identifier_value(b.get("성별", ""))
                if ag and bg:
                    return (
                        f"• {_weekly_report_semantic_name(pname)} {ag} 평균 {compact_money(a['평균매출'])} / "
                        f"{bg} 평균 {compact_money(b['평균매출'])} → {ag} 중심 편성 및 고성과·미발송 SEG 순차 TEST"
                    )
    if best_target:
        return (
            f"• {best_target['label']} SPM {best_target['spm']:.1f}로 금주 타겟 중 최고 → "
            "해당 타겟 내 고성과 상품 중심 재편성 및 미발송 SEG 순차 TEST"
        )
    return "• 타겟별 반복 성과가 확인된 상품 중심으로 고성과·미발송 SEG 순차 TEST"


def _weekly_build_final_compact_sections(week, year, pw, sw, products_all, sends_all, week_end):
    """최종 주간보고 표시 전용: 상품 3개 / 편성 3개 / 차주 4개로 강제 제한."""
    amount_total = float(pd.to_numeric(pw.get("주문금액", pd.Series(dtype=float)), errors="coerce").fillna(0).sum())
    pcol = _weekly_product_col(pw) or "상품명"

    # ---------- 상품 운영 시사점 ----------
    product_lines = []
    core = _weekly_current_core_rows(pw)
    if not core.empty:
        core_amt = float(pd.to_numeric(core["주문금액"], errors="coerce").fillna(0).sum())
        core_share = core_amt / amount_total * 100 if amount_total else 0
        core_names_df = (
            core.groupby(pcol, as_index=False)["주문금액"].sum()
            .sort_values("주문금액", ascending=False)
            .head(4)
        )
        core_names = [_weekly_report_semantic_name(x) for x in core_names_df[pcol].astype(str)]
        product_lines.append(
            f"• 핵심상품 매출 집중 : 500만원 이상 {len(core)}건이 전체 주문금액의 {core_share:.1f}% 차지 → "
            f"{'·'.join(core_names)} 중심 재편성 검토"
        )

    labels = _weekly_normalize_operation_labels(pw)
    new_core_names = []
    if labels is not None:
        new_mask, _ = _weekly_operation_masks(labels)
        new_df = pw[new_mask].copy()
        if not new_df.empty:
            new_g = new_df.groupby(pcol, as_index=False)["주문금액"].sum().sort_values("주문금액", ascending=False)
            high_new = new_g[new_g["주문금액"] >= 5_000_000].head(3)
            if high_new.empty:
                high_new = new_g[new_g["주문금액"] >= 3_000_000].head(2)
            if not high_new.empty:
                new_core_names = [
                    f"{_weekly_report_semantic_name(r[pcol])} {compact_money(r['주문금액'])}"
                    for _, r in high_new.iterrows()
                ]
                product_lines.append(
                    f"• 신규 고성과 확인 : {' / '.join(new_core_names)} → 동일 타겟 추가 검증 후 운영 확대 판단"
                )

    cat_col = _weekly_category_col(pw)
    category_top_text = ""
    if cat_col:
        cat = pw.copy()
        cat["_amt_rpt"] = pd.to_numeric(cat["주문금액"], errors="coerce").fillna(0)
        cg = cat.groupby(cat_col, as_index=False)["_amt_rpt"].sum().sort_values("_amt_rpt", ascending=False)
        if not cg.empty and amount_total:
            top_cat = str(cg.iloc[0][cat_col])
            top_share = float(cg.iloc[0]["_amt_rpt"]) / amount_total * 100
            top_sub = cat[cat[cat_col].astype(str).eq(top_cat)]
            has_low = bool((top_sub["_amt_rpt"] < 1_000_000).any())
            if has_low:
                product_lines.append(
                    f"• 상품별 성과 편차 : {top_cat} 매출 비중 {top_share:.1f}%이나 100만원 미만 상품 혼재 → "
                    "카테고리보다 검증 상품 중심 편성 필요"
                )
            else:
                product_lines.append(
                    f"• 상품별 성과 편차 : {top_cat} 매출 비중 {top_share:.1f}% → "
                    "카테고리 비중보다 반복 고성과 상품 중심 편성 필요"
                )
            category_top_text = " / ".join(
                f"{str(r[cat_col])} {float(r['_amt_rpt'])/amount_total*100:.1f}%" for _, r in cg.head(3).iterrows()
            )

    # 데이터 근거가 부족하면 기존 엔진의 짧은 핵심문장만 보완용으로 사용
    product_lines = product_lines[:3]

    # ---------- 편성 운영 시사점 ----------
    op_lines = []
    if labels is not None:
        new_mask, rerun_mask = _weekly_operation_masks(labels)
        new_df, re_df = pw[new_mask], pw[rerun_mask]
        if not new_df.empty and not re_df.empty:
            n_avg = float(pd.to_numeric(new_df["주문금액"], errors="coerce").fillna(0).mean())
            r_avg = float(pd.to_numeric(re_df["주문금액"], errors="coerce").fillna(0).mean())
            if r_avg >= n_avg:
                title = "재편성 성과 우위"
                action = "검증 상품 중심 재편성 유지 / 신규·유사신규 선별 TEST"
            else:
                title = "신규·유사신규 성과 우위"
                action = "신규·유사신규 고성과 후보 확대 / 재편성 상품 선별 운영"
            op_lines.append(
                f"• {title} : 신규·유사신규 평균 {compact_money(n_avg)} / 재편성 평균 {compact_money(r_avg)} → {action}"
            )

    best_target = _weekly_best_target_spm(sw)
    time_pattern = _recent_4week_time_pattern(str(week), int(year), sends_all)
    time_text = ""
    if time_pattern and time_pattern.get("time"):
        tw, tc, tn = time_pattern["time"]
        if tc >= 3:
            time_text = f"최근 {tn}주 중 {tc}주 {str(tw)[:5]} SPM 최고"
    if best_target or time_text:
        facts = []
        if best_target:
            facts.append(f"{best_target['label']} SPM {best_target['spm']:.1f}")
        if time_text:
            facts.append(time_text)
        op_lines.append(
            f"• 고성과 조합 확인 : {' / '.join(facts)} → 상품·타겟·시간대 반복 조합 축적 필요"
        )

    if category_top_text:
        op_lines.append(
            f"• 검증 상품 중심 편성 : {category_top_text} → 카테고리 매출 비중보다 "
            "300만원·500만원 이상 반복 달성 상품 중심 우선순위 설정"
        )
    else:
        ge3 = int((pd.to_numeric(pw["주문금액"], errors="coerce").fillna(0) >= 3_000_000).sum()) if "주문금액" in pw.columns else 0
        ge5 = int((pd.to_numeric(pw["주문금액"], errors="coerce").fillna(0) >= 5_000_000).sum()) if "주문금액" in pw.columns else 0
        op_lines.append(
            f"• 검증 상품 중심 편성 : 300만원 이상 {ge3}건 / 500만원 이상 {ge5}건 → 반복 달성 상품 중심 우선순위 설정"
        )
    op_lines = op_lines[:3]

    # ---------- 차주 운영 제안 ----------
    next_lines = []
    # ① 핵심상품 재편성
    if not core.empty:
        core_week = pw[pw[pcol].isin(core[pcol])].groupby(pcol, as_index=False)["주문금액"].sum().sort_values("주문금액", ascending=False)
        core_names = [_weekly_report_semantic_name(x) for x in core_week[pcol].astype(str).head(4)]
    else:
        top_week = pw.groupby(pcol, as_index=False)["주문금액"].sum().sort_values("주문금액", ascending=False).head(4)
        core_names = [_weekly_report_semantic_name(x) for x in top_week[pcol].astype(str)]
    next_lines += [
        "① 핵심상품 재편성",
        f"• {'·'.join(core_names)} 우선 검토 → 고성과 타겟 중심 재현 여부 확인" if core_names else "• 고성과 상품 우선 재편성 검토 → 최근 고성과 타겟 중심 재현 여부 확인",
        "",
    ]

    # ② 고성과 타겟 확대
    next_lines += [
        "② 고성과 타겟 확대",
        _weekly_target_expansion_line(pw, products_all, week_end, best_target),
        "",
    ]

    # ③ 저성과 상품 교체
    current_names = set(pw[pcol].dropna().astype(str))
    repeated_bad = []
    try:
        bad_names = _v4468_repeated_underperformer_names(products_all, week_end)
        for name in bad_names:
            if str(name) in current_names:
                repeated_bad.append(_weekly_report_semantic_name(name))
    except Exception:
        repeated_bad = []
    repeated_bad = list(dict.fromkeys(repeated_bad))[:3]
    if not repeated_bad:
        poor = pw.groupby(pcol, as_index=False)["주문금액"].sum().sort_values("주문금액")
        poor = poor[poor["주문금액"] < 1_000_000]
        repeated_bad = [_weekly_report_semantic_name(x) for x in poor[pcol].astype(str).head(3)]
    next_lines += [
        "③ 저성과 상품 교체",
        f"• {'·'.join(repeated_bad)} 등 반복 저성과 상품 우선순위 하향 → 동일 카테고리 내 검증 상품으로 교체 검토" if repeated_bad else "• 반복 저성과 상품 우선순위 하향 → 동일 카테고리 내 검증 상품으로 교체 검토",
        "",
    ]

    # ④ 신규·유사신규 발굴
    new_core_short = []
    if labels is not None:
        new_mask, _ = _weekly_operation_masks(labels)
        new_df = pw[new_mask].copy()
        if not new_df.empty:
            ng = new_df.groupby(pcol, as_index=False)["주문금액"].sum().sort_values("주문금액", ascending=False)
            ng = ng[ng["주문금액"] >= 5_000_000].head(2)
            new_core_short = [f"{_weekly_report_semantic_name(r[pcol])} {compact_money(r['주문금액'])}" for _, r in ng.iterrows()]
    month = _weekly_selected_month(pw, week_end)
    if month in [6, 7, 8]:
        discovery = "간편식·냉방가전 신규·유사신규 후보 추가 TEST"
    elif category_top_text:
        discovery = "고성과 카테고리 인접 신규·유사신규 후보 추가 TEST"
    else:
        discovery = "검증 상품과 유사한 가격·구성의 신규·유사신규 후보 추가 TEST"
    if new_core_short:
        next_body = f"• {' / '.join(new_core_short)} → 우선 재편성 / {discovery}"
    else:
        next_body = f"• 금주 신규·유사신규 성과를 기준으로 {discovery}"
    next_lines += ["④ 신규·유사신규 발굴", next_body]

    return product_lines, op_lines, next_lines


def build_weekly_analysis(week, year, pw, sw, products_all, sends_all) -> str:
    """선택 주차 기준 통합 주간 인사이트 엔진.
    2025년 최초 데이터부터 향후 누적되는 모든 주차에 동일 규칙을 적용하며,
    선택 주차 종료일 이후 데이터는 비교/누적/추천 근거에서 제외한다.
    """
    _week_end = pd.to_datetime(pw["_date"], errors="coerce").max() if "_date" in pw.columns and not pw.empty else pd.NaT
    # 모든 helper가 동일 cutoff context만 사용하도록 원본을 즉시 차단
    products_all = _weekly_cutoff_history(products_all, _week_end)
    weekly_context_products = products_all
    weekly_context_month = _weekly_selected_month(pw, _week_end)
    if sends_all is not None and not sends_all.empty and pd.notna(_week_end):
        _sdate_col = "_date" if "_date" in sends_all.columns else first_col(sends_all, ["발송일시2", "발송일", "날짜", "일자"])
        if _sdate_col:
            _sdates = pd.to_datetime(sends_all[_sdate_col], errors="coerce")
            sends_all = sends_all[_sdates.notna() & (_sdates <= _week_end)].copy()
    send_col = first_col(sw, ["발송 성공 건수", "총 발송 건수"])
    click_col = first_col(sw, ["클릭 수(uniq)", "클릭 수"])

    send_count = float(sw[send_col].sum())
    click_count = float(sw[click_col].sum())
    order_count = float(sw["주문건수"].sum())
    qty = float(sw["주문수량"].sum())
    amount = float(sw["주문금액"].sum())
    ctr = click_count / send_count if send_count else 0
    cvr = order_count / click_count if click_count else 0
    aov = amount / order_count if order_count else 0
    spm = amount / send_count if send_count else 0

    # 전주 비교
    all_weeks = sends_all[sends_all["_year"] == year].groupby("주차")["_date"].min().sort_values()
    week_names = [str(x) for x in all_weeks.index]
    prev_sw = pd.DataFrame()
    prev_pw = pd.DataFrame()
    if week in week_names and week_names.index(week) > 0:
        prev_week = week_names[week_names.index(week)-1]
        prev_sw = sends_all[(sends_all["_year"] == year) & (sends_all["주차"].astype(str) == prev_week)].copy()
        prev_pw = products_all[(products_all["_year"] == year) & (products_all["주차"].astype(str) == prev_week)].copy()

    _pcol = _weekly_product_col(pw)
    _prev_pcol = _weekly_product_col(prev_pw)
    unique_products = int(pw[_pcol].nunique()) if _pcol and not pw.empty else len(pw)
    prev_unique_products = int(prev_pw[_prev_pcol].nunique()) if _prev_pcol and not prev_pw.empty else len(prev_pw)
    send_runs = _unique_send_count(sw)
    prev_send_runs = _unique_send_count(prev_sw)

    if not prev_sw.empty:
        psend = float(prev_sw[send_col].sum())
        pclick = float(prev_sw[click_col].sum())
        porders = float(prev_sw["주문건수"].sum())
        pqty = float(prev_sw["주문수량"].sum())
        pamount = float(prev_sw["주문금액"].sum())
        pctr = pclick / psend if psend else 0
        pcvr = porders / pclick if pclick else 0
        paov = pamount / porders if porders else 0
        pspm = pamount / psend if psend else 0
        # 주간 요약은 KPI 3행(•) + 핵심 해석 2행(:)으로 고정
        order_delta = (order_count - porders) / abs(porders) if porders else 0
        amount_delta = (amount - pamount) / abs(pamount) if pamount else 0
        spm_delta = (spm - pspm) / abs(pspm) if pspm else 0
        send_delta = (send_count - psend) / abs(psend) if psend else 0

        summary = [
            f"• 발송횟수 {send_runs:,}회({_weekly_plain_delta(send_runs,prev_send_runs)}) / 편성건수 {len(pw):,}건({_weekly_plain_delta(len(pw),len(prev_pw))}) / 고유상품 {unique_products:,}개({_weekly_plain_delta(unique_products,prev_unique_products)}) / 발송건수 {int(send_count):,}건({_weekly_plain_delta(send_count,psend)}) 운영",
            f"• 주문건수 {int(order_count):,}건({_weekly_plain_delta(order_count,porders)}) / 주문수량 {int(qty):,}건({_weekly_plain_delta(qty,pqty)}) / 주문금액 {compact_money(amount)}({_weekly_plain_delta(amount,pamount)}) 기록",
            f"• CTR {ctr*100:.1f}%({_weekly_plain_delta(ctr,pctr,True)}) / CVR {cvr*100:.1f}%({_weekly_plain_delta(cvr,pcvr,True)}) / 객단가 {int(aov):,}원({_weekly_plain_delta(aov,paov)}) / SPM {spm:.1f}({_weekly_plain_delta(spm,pspm)}) 기록",
        ]

        # 규모 변화와 성과 변화를 정확히 분리해 해석
        _scale_changes = {
            "발송횟수": send_runs - prev_send_runs,
            "편성건수": len(pw) - len(prev_pw),
            "발송건수": send_count - psend,
        }
        _all_scale_down = all(v < 0 for v in _scale_changes.values())
        _any_scale_down = any(v < 0 for v in _scale_changes.values())

        if _any_scale_down and amount > pamount and ctr >= pctr and cvr >= pcvr and spm > pspm:
            if _all_scale_down:
                summary.append(": 발송횟수·편성건수·발송건수 감소에도 주문건수·주문금액 및 CTR·CVR·SPM이 모두 개선되며 전주 대비 높은 발송 효율 기록")
            else:
                summary.append(": 발송 규모 일부 축소에도 주문건수·주문금액 및 CTR·CVR·SPM이 모두 개선되며 전주 대비 높은 발송 효율 기록")
        elif amount > pamount and spm > pspm:
            summary.append(": 주문금액과 SPM이 함께 개선되며 전주 대비 매출 및 발송 효율 상승")
        elif amount < pamount and spm < pspm:
            summary.append(": 주문금액과 SPM이 함께 감소해 전주 대비 매출 및 발송 효율 둔화")
        else:
            summary.append(": 발송 규모와 주요 성과지표의 증감이 혼재해 상품·타겟별 기여도 추가 확인 필요")

        if order_delta > 0 and spm_delta > 0:
            if send_delta < -0.0005:
                summary.append(
                    f": 특히 주문건수 {order_delta*100:+.1f}%, SPM {spm_delta*100:+.1f}%로 "
                    f"발송건수 {send_delta*100:+.1f}% 축소에도 구매전환 및 매출 효율 크게 개선"
                )
            elif send_delta > 0.0005:
                summary.append(
                    f": 발송건수 {send_delta*100:+.1f}% 증가 대비 주문건수 {order_delta*100:+.1f}%, "
                    f"SPM {spm_delta*100:+.1f}%로 구매전환 및 매출 효율 크게 개선"
                )
            else:
                summary.append(
                    f": 발송건수 동일 수준에서 주문건수 {order_delta*100:+.1f}%, "
                    f"SPM {spm_delta*100:+.1f}%로 구매전환 및 매출 효율 크게 개선"
                )
        elif amount_delta > 0:
            if order_delta < 0 and aov > paov:
                summary.append(
                    f": 주문건수 감소에도 객단가 상승으로 주문금액 {amount_delta*100:+.1f}% 증가 → "
                    "고단가·핵심 상품의 매출 기여 확대"
                )
            else:
                summary.append(
                    f": 주문금액 {amount_delta*100:+.1f}% 증가 → 매출 성장 기여 상품과 타겟 중심의 재현 조건 확인 필요"
                )
        elif amount_delta < 0:
            # 실제 확인된 하락 근거만 구체화
            _decline_evidence = []
            try:
                _weekly_amounts = pd.to_numeric(pw["주문금액"], errors="coerce").fillna(0)
                _low_share = float((_weekly_amounts < 1_000_000).mean()) if len(_weekly_amounts) else 0
                if _low_share >= 0.25:
                    _decline_evidence.append(f"100만원 미만 편성 비중 {_low_share*100:.1f}%")
            except Exception:
                pass

            if _decline_evidence:
                summary.append(
                    f": 주문금액 {amount_delta*100:+.1f}%, SPM {spm_delta*100:+.1f}%로 매출 효율이 함께 둔화되고 "
                    f"{'·'.join(_decline_evidence)}가 확인돼 저성과 상품 구성 점검 필요"
                )
            else:
                summary.append(
                    f": 주문금액 {amount_delta*100:+.1f}%, SPM {spm_delta*100:+.1f}%로 매출 효율이 함께 둔화돼 "
                    "상품·타겟·편성 조건별 하락 요인 점검 필요"
                )
        # 고성과 상품·타겟 중심의 매출 형성 여부를 별도 해석
        try:
            _summary_core = _weekly_current_core_rows(pw)
            _summary_core_share = (
                float(pd.to_numeric(_summary_core["주문금액"], errors="coerce").fillna(0).sum()) / amount * 100
                if not _summary_core.empty and amount else 0
            )
            if _summary_core_share > 0:
                summary.append(
                    ": 고성과 상품과 우수 타겟 중심 매출 형성 → "
                    "상품·가격·타겟·SEG별 재현 조건 축적 필요"
                )
            else:
                summary.append(
                    ": 상품별 성과 편차를 기준으로 가격·타겟·SEG별 재현 조건 추가 축적 필요"
                )
        except Exception:
            summary.append(
                ": 고성과 상품과 우수 타겟 중심 매출 형성 여부 확인 → "
                "상품·가격·타겟·SEG별 재현 조건 축적 필요"
            )

    else:
        summary = [
            f"• 발송횟수 {send_runs:,}회 / 편성건수 {len(pw):,}건 / 고유상품 {unique_products:,}개 / 발송건수 {int(send_count):,}건 운영",
            f"• 주문건수 {int(order_count):,}건 / 주문수량 {int(qty):,}건 / 주문금액 {compact_money(amount)} 기록",
            f"• CTR {ctr*100:.1f}% / CVR {cvr*100:.1f}% / 객단가 {int(aov):,}원 / SPM {spm:.1f} 기록",
            ": 전주 비교 데이터가 없어 금주 실적을 기준으로 상품·타겟·편성 효율 확인",
        ]

    week_end = pd.to_datetime(pw["_date"], errors="coerce").max()

    # 상품별 주간 집계
    rank = pw.groupby("상품명",as_index=False).agg(
        주문금액=("주문금액","sum"),
        운영횟수=("상품명","size")
    ).sort_values("주문금액",ascending=False)

    # 핵심성과는 "편성 건" 기준으로 직접 계산
    core_rows = _weekly_current_core_rows(pw)

    # 저성과는 상품 주간합산 기준을 유지
    poor = rank[rank["주문금액"]<1_000_000]

    product_points = []

    # 핵심상품 집중도: 편성 건 기준 500만원 이상 row 직접 집계
    if not core_rows.empty and amount > 0:
        core_amt = pd.to_numeric(core_rows["주문금액"], errors="coerce").fillna(0)
        core_sum = float(core_amt.sum())
        core_share = core_sum / amount * 100
        core_names_raw = (
            core_rows.assign(_amt=core_amt)
            .sort_values("_amt", ascending=False)["상품명"]
            .astype(str).drop_duplicates().head(4).tolist()
        )
        core_names = "·".join(_weekly_short_display_name(x) for x in core_names_raw)
        if core_share >= 50:
            product_points.append(
                f"• 핵심 상품 매출 집중 : 편성 건 기준 500만원 이상 핵심 성과 {len(core_rows)}건이 전체 주문금액의 {core_share:.1f}% 차지, "
                f"{core_names} 등 상위 상품 중심으로 매출 집중 > 검증 상품 재편성과 신규·유사신규 후보 발굴을 병행해 핵심 상품군 확대 필요"
            )
        else:
            product_points.append(
                f"• 핵심 상품 매출 집중 : 편성 건 기준 500만원 이상 핵심 성과 {len(core_rows)}건이 전체 주문금액의 {core_share:.1f}% 차지, "
                f"{core_names} 등이 주간 매출 견인 > 핵심 상품은 유지하되 특정 상품 의존도 점검 필요"
            )

    # 최고매출 상품: 실제 반복횟수/회당 성과 근거 반영
    if not rank.empty:
        r = rank.iloc[0]
        pname = str(r["상품명"])
        wh = pw[pw["상품명"].astype(str) == pname].copy()
        wk_amounts = pd.to_numeric(wh["주문금액"], errors="coerce").fillna(0)
        ge3 = int((wk_amounts >= 3_000_000).sum())
        count = len(wh)
        short = _short_weekly_product_name(pname)
        if count >= 2:
            product_points.append(
                f"• {_with_topic(short)} 금주 {count}회 편성 중 {ge3}회 300만원 이상을 기록하고 누적 {compact_money(float(r['주문금액']))}으로 주간 상품 중 최고 매출 기록. 회차별 주문금액과 타겟별 성과를 실제 비교해 반복 운영 지속 여부를 판정하는 것이 적절합니다."
            )
        else:
            product_points.append(
                f"• {_with_topic(short)} 금주 {compact_money(float(r['주문금액']))}으로 주간 상품 중 최고 매출 기록. 동일 타겟 1회 추가 검증 후 유사 성과가 유지되면 운영 확대를 검토할 수 있습니다."
            )

    # 카테고리별 성과 편차: 실제 대카테고리 row에서 동적 생성
    _cat_col = _weekly_category_col(pw)
    if _cat_col and amount > 0:
        _category_rows = []
        for _cat_name, _cg in pw.groupby(_cat_col, dropna=False):
            _cat_name = str(_cat_name).strip()
            if not _cat_name or _cat_name.lower() == "nan":
                continue
            _cat_amt = float(pd.to_numeric(_cg["주문금액"], errors="coerce").fillna(0).sum())
            _cat_share = _cat_amt / amount * 100 if amount else 0
            _under = (
                _cg.groupby("상품명", as_index=False)["주문금액"].sum()
                   .query("주문금액 < 1000000")
                   .sort_values("주문금액")
            )
            if _under.empty:
                continue
            _under_names = [_weekly_short_display_name(x) for x in _under["상품명"].astype(str).head(4)]
            _category_rows.append((_cat_share, _cat_name, _under_names))

        # 매출 비중과 저성과 동시 발생이 가장 큰 대표 카테고리 1개만 노출
        for _cat_share, _cat_name, _under_names in sorted(_category_rows, reverse=True)[:1]:
            product_points.append(
                f"• {_cat_name} 상품별 편차 확대 : {_cat_name}은 전체 주문금액의 {_cat_share:.1f}%를 차지했으나 "
                f"{', '.join(_under_names)} 등 일부 상품은 100만원 미만 기록 > "
                f"카테고리 자체보다 상품 대중성·구성·가격 경쟁력 영향이 큰 만큼 과거 MMS 고성과 검증 상품 중심 교체 편성 필요"
            )

    # 부진 상품 중 가격 근거를 제시할 수 있는 대표 1개
    if not poor.empty:
        price_col = first_col(pw, ["멤버십 혜택가", "행사가", "판매가", "혜택가"])
        if price_col:
            for _, pr in poor.head(6).iterrows():
                pname = str(pr["상품명"])
                sub = pw[pw["상품명"].astype(str) == pname].copy()
                if sub.empty:
                    continue
                sale = pd.to_numeric(sub[price_col], errors="coerce").dropna()
                if sale.empty:
                    continue
                unit_phrase = _unit_price_phrase(pname, float(sale.iloc[-1]))
                hist = _weekly_product_history_stats(pname, weekly_context_products, week_end)
                if unit_phrase and hist and hist["count"] >= 2:
                    price_text = ""
                    if hist["sale_min"] is not None and hist["sale_max"] is not None:
                        if abs(hist["sale_max"] - hist["sale_min"]) / max(hist["sale_min"],1) <= 0.1:
                            price_text = f" 과거에도 유사한 가격대({hist['sale_min']:,.0f}~{hist['sale_max']:,.0f}원)로 운영됐습니다."
                    hp = _latest_and_high_perf_price(pname, weekly_context_products)
                    hp_text = ""
                    if hp and hp["high_perf_avg_price"]:
                        hp_text = f" 과거 500만원 이상 고성과 운영 당시 평균 혜택가는 {hp['high_perf_avg_price']:,.0f}원이었습니다."
                    product_points.append(
                        f"• {_with_topic(_short_weekly_product_name(pname))} 금번 {unit_phrase} 수준임에도 100만원 미만을 기록.{price_text}{hp_text} 과거 유사 가격 조건에서도 반복적으로 100만원 미만이 확인된 경우에 한해 가격보다 MMS 메인 상품 적합도 이슈로 판단하고 편성 우선순위를 조정하는 것이 적절합니다."
                    )
                    break

    # 성별·연령·SEG × 반복 운영 자동 판정
    # 프로모션은 이 판정에서 제외하고 실제 운영횟수·매출·SPM·고성과율만 사용
    if not rank.empty:
        target_sentence_added = 0
        for pname in rank.head(10)["상품명"].astype(str):
            ta = _product_target_strength_analysis(pname, weekly_context_products, week_end)
            sentence = _target_strength_sentence(pname, ta)
            if sentence:
                product_points.append(sentence)
                target_sentence_added += 1
            if target_sentence_added >= 2:
                break

    # 프로모션 효과 분리: 일반기간에서도 성과가 유지되는지 확인
    if not rank.empty:
        for pname in rank.head(8)["상품명"].astype(str):
            ps = _promotion_performance_stats(pname, weekly_context_products)
            if not ps or ps["promo_n"] < 1 or ps["normal_n"] < 1:
                continue
            pa, na = ps["promo_avg"], ps["normal_avg"]
            if na > 0 and pa / na >= 1.8:
                product_points.append(
                    f"• {_with_topic(_short_weekly_product_name(pname))} 프로모션 기간 평균 {compact_money(pa)} 대비 일반기간 평균 {compact_money(na)}으로 성과 차이가 커 프로모션 의존도가 높은 상품 일반기간에는 동일 수준의 재편성을 지양하고 프로모션 연계 운영을 우선 검토하는 것이 적절합니다."
                )
                break
            elif na >= 3_000_000:
                product_points.append(
                    f"• {_with_topic(_short_weekly_product_name(pname))} 프로모션 기간 평균 {compact_money(pa)}, 일반기간 평균 {compact_money(na)}으로 일반 운영에서도 안정적인 성과가 확인 프로모션 여부와 무관하게 고성과 타겟 중심의 재편성 후보로 활용할 수 있습니다."
                )
                break

    # 편성 운영 시사점
    seg = grouped_send_table(sw,["성별","연령"])
    weekday = grouped_send_table(sw,["요일"])
    time_df = grouped_send_table(sw,["시간대"])
    big_cat = pw.groupby("대카",as_index=False)["주문금액"].sum().sort_values("주문금액",ascending=False)

    op = []
    if not seg.empty:
        s = seg.loc[seg["SPM"].idxmax()]
        g = str(s["성별"]); a = clean_identifier_value(s["연령"])
        top_products = _dominant_target_products(pw, g, a, 3)
        if top_products:
            op.append(
                f"• {g}{a}은 {', '.join(top_products)} 등 고성과 상품이 함께 편성된 가운데 SPM {s['SPM']:.1f}를 기록. 타겟 자체가 우수하다고 단정하기보다 해당 타겟에서 반복적으로 성과가 확인된 상품군과 SEG를 우선 확인하고, 동일 조건에서 재현 여부를 검증한 뒤 유사 상품 재편성과 미발송 SEG 확대 TEST에 활용하는 것이 좋습니다."
            )

    # 최근 4주 반복성 실제 계산: 3주 이상 동일 우위일 때만 강한 시사점 생성
    pattern4 = _recent_4week_time_pattern(week, year, sends_all)
    if pattern4 and pattern4.get("time"):
        tname, tcnt, ttotal = pattern4["time"]
        if tcnt >= 3:
            op.append(
                f"• 최근 {ttotal}주 중 {tcnt}주에서 {tname} 시간대가 SPM 최고를 기록해 시간대 우위가 반복 확인. 해당 시간대에 편성된 고성과 상품·타겟 조합을 기준으로 핵심 상품 우선 배치 TEST를 확대하는 것이 적절합니다."
            )
    if pattern4 and pattern4.get("day"):
        dname, dcnt, dtotal = pattern4["day"]
        if dcnt >= 3:
            op.append(
                f"• 최근 {dtotal}주 중 {dcnt}주에서 {dname}요일이 SPM 최고를 기록해 요일별 효율 차이가 반복 확인. 동일 요일의 상품 구성과 타겟 조건을 함께 비교해 재현 가능한 편성 조건으로 활용할 필요가 있습니다."
            )

    if not big_cat.empty and big_cat["주문금액"].sum()>0:
        total = big_cat["주문금액"].sum()
        cats = ", ".join(f"{r['대카']} {r['주문금액']/total*100:.1f}%" for _,r in big_cat.head(3).iterrows())
        op.append(
            f"• 대카테고리 매출은 {cats} 순으로 구성됐습니다. 카테고리 비중만으로 편성 우선순위를 정하기보다 카테고리 내 과거 300만원·500만원 이상 달성 횟수와 가격 경쟁력을 함께 비교해 검증 상품 중심으로 편성을 정교화할 필요가 있습니다."
        )


    # 반복 운영 상품: generic 문장을 실제 회차별 판정 문장으로 교체
    _repeat_replaced = []
    _repeat_done = set()
    for _s in product_points:
        _matched = False
        for _pname in pd.Series(pw.get("상품명", [])).dropna().astype(str).unique() if "상품명" in pw.columns else []:
            _short = _safe_product_label(_pname)
            if _short and _short in str(_s):
                _rows = pw[pw["상품명"].astype(str) == str(_pname)] if "상품명" in pw.columns else pd.DataFrame()
                if len(_rows) >= 2 and ("회차별" in str(_s) or "편성 중" in str(_s)):
                    _actual = _repeat_operation_sentence(_pname, pw)
                    if _actual and _pname not in _repeat_done:
                        _repeat_replaced.append(_actual)
                        _repeat_done.add(_pname)
                        _matched = True
                        break
        if not _matched:
            _repeat_replaced.append(_s)
    product_points = _repeat_replaced

    # 상품 운영 시사점 중복 제거: 동일 문장/동일 반복판정 중복 방지
    _pp_seen = set()
    _pp_dedup = []
    for _s in product_points:
        _key = re.sub(r"\s+", " ", str(_s)).strip()
        if _key and _key not in _pp_seen:
            _pp_seen.add(_key)
            _pp_dedup.append(_s)
    product_points = _pp_dedup

    # 차주 운영 제안: 개수 제한 없이 실제 근거가 있는 제안만 우선순위 순으로 노출
    nxt = []
    ranked_actions = _next_week_action_candidates(pw, weekly_context_products, week_end)

    # 유형별 중복을 제한하되 전체 개수는 제한하지 않음.
    # 즉시 재편성은 상품별 최대 2건, 나머지는 유형별 1건 우선.
    used_kinds = {}
    seen_sentences = set()

    for score, kind, sentence in ranked_actions:
        limit = 2 if kind == "즉시 재편성" else 1
        if used_kinds.get(kind, 0) >= limit:
            continue
        clean_sentence = sentence.strip()
        if not clean_sentence or clean_sentence in seen_sentences:
            continue
        nxt.append("• " + clean_sentence)
        seen_sentences.add(clean_sentence)
        used_kinds[kind] = used_kinds.get(kind, 0) + 1

    # 시즌성 실제 상품 근거는 항상 별도 축으로 노출.
    seasonal_evidence = _seasonal_action_sentence(weekly_context_products, week_end)

    # 선택 주차 월과 맞지 않는 시즌 추천은 차단
    if seasonal_evidence and weekly_context_month:
        _season_text = str(seasonal_evidence)
        if weekly_context_month not in [6, 7, 8]:
            if any(k in _season_text for k in ["여름", "폭염", "장마", "냉방", "우양산", "보양식"]):
                seasonal_evidence = None
        elif weekly_context_month in [6, 7, 8]:
            pass

    if seasonal_evidence:
        clean = seasonal_evidence.strip()
        if clean and clean not in seen_sentences:
            nxt.append(clean)
            seen_sentences.add(clean)
    else:
        # 실제 과거 시즌 고성과 상품 근거가 전혀 없을 때만 편성 횟수형 fallback 사용
        season_gap = _season_gap_action(pw, weekly_context_products, week_end)
        if season_gap:
            clean = ("• " + season_gap).strip()
            if clean not in seen_sentences:
                nxt.append(clean)
                seen_sentences.add(clean)

    # 최신 NAVER 외부 트렌드는 내부 MMS 근거까지 교차검증된 경우 별도 노출.
    # 다른 제안이 많아도 개수 제한 때문에 잘리지 않음.
    latest_trend_action = _latest_trend_action_sentence(weekly_context_products, week_end)
    if latest_trend_action:
        clean = latest_trend_action.strip()
        if clean and clean not in seen_sentences:
            nxt.append(clean)
            seen_sentences.add(clean)

    # 근거형 제안이 거의 없을 때만 일반 원칙 보완
    if len(nxt) < 3:
        poor_now = pw.groupby("상품명", as_index=False)["주문금액"].sum()
        poor_now = poor_now[poor_now["주문금액"] < 1_000_000]
        if not poor_now.empty:
            fallback_sentence = (
                "• 금주 100만원 미만 상품은 과거 운영 이력·개당/장당 실구매가·타겟별 성과에서 "
                "개선 근거가 확인되는 경우에만 재TEST하고, 동일 조건 반복 부진 상품은 검증된 대체 상품으로 "
                "교체하는 것이 적절합니다."
            )
            if fallback_sentence not in seen_sentences:
                nxt.append(fallback_sentence)
                seen_sentences.add(fallback_sentence)

    # 모든 주차 공통 최종 중복 제거:
    # 동일 product master가 여러 추천 규칙에 걸리면 근거를 하나로 병합해 1회만 노출
    nxt = _merge_same_product_recommendations(nxt, weekly_context_products)
    nxt = _v4468_guard_season_conflicts(nxt, weekly_context_products, _week_end)

    
    # -------------------------------------------------
    # -------------------------------------------------
    # V4.4.35 주간 분석: 선택 주차 데이터 기반 동적 출력
    # - 특정 주차/상품/수치 하드코딩 금지
    # - 기존 동적 엔진이 생성한 summary/product_points/op/nxt만 사용
    # - 모든 bullet을 "항목명 : 근거 > 액션" 형식으로 정규화
    # -------------------------------------------------

    def _split_embedded_bullets(raw):
        """한 문자열 안에 붙어버린 '•'를 실제 개별 항목으로 분리."""
        s = str(raw or "").strip()
        if not s:
            return []
        parts = re.split(r"\s*•\s*", s)
        return [p.strip() for p in parts if p.strip()]

    def _clean_weekly_title(title: str) -> str:
        title = re.sub(r"^•\s*", "", str(title or "")).strip()
        title = re.sub(r"\s+", " ", title)
        title = re.sub(r"\s+상품$", "", title).strip()
        return title

    def _short_product_name(name: str) -> str:
        return _weekly_short_display_name(name)


    def _weekly_context_month():
        return weekly_context_month


    def _seasonal_discovery_title(kind: str) -> str:
        m = _weekly_context_month()
        prefix = f"{m:02d}월" if m else "시즌"
        if kind == "cooling":
            return f"{prefix} 냉방가전 신규·유사신규 발굴"
        if kind == "umbrella":
            return f"{prefix} 우양산 신규·유사신규 발굴"
        return f"{prefix} 신규·유사신규 발굴"

    def _infer_weekly_title(s: str, default_title="운영 인사이트") -> str:
        s = str(s or "").strip()
        if "500만원 이상 핵심 상품" in s or "핵심 성과" in s:
            return "핵심 상품 매출 집중"
        if "100만원 미만" in s and ("고유 상품" in s or "저성과 상품" in s):
            return "저성과 상품 효율 점검"
        if "대카테고리 매출" in s:
            return "카테고리보다 검증 상품 중심 편성"
        # 실제 카테고리명 기반 동적 제목
        mcat = re.search(r"([가-힣A-Za-z0-9/·&]+)\s+상품별 편차 확대", s)
        if mcat:
            return f"{mcat.group(1)} 상품별 편차 확대"
        mcat = re.search(r"([가-힣A-Za-z0-9/·&]+)\s+상품 교체", s)
        if mcat:
            return f"{mcat.group(1)} 상품 교체"
        if re.search(r"최근\s+\d+주\s+중\s+\d+주", s) and "요일" in s and "SPM 최고" in s:
            return "요일별 편성 조건 검증"
        if "신규·유사신규" in s and "재편성" in s and ("평균" in s or "비중" in s):
            return "신규·유사신규 성과 비교"
        if re.search(r"최근\s+\d+주\s+중\s+\d+주", s) and "시간대" in s and "SPM 최고" in s:
            return "시간대별 편성 조건 검증"
        if "SPM" in s and ("함께 편성" in s or "고성과 상품" in s):
            return "고성과 상품 × 적합 타겟 조합 강화"
        if "전년 동시점" in s and any(k in s for k in ["써큘", "서큘", "선풍기", "냉방"]):
            return _seasonal_discovery_title("cooling")
        if "전년 동시점" in s and any(k in s for k in ["우양산", "양산", "우산"]):
            return _seasonal_discovery_title("umbrella")

        # 성별 타겟 비교
        if (("여성 타겟" in s and "남성 평균" in s) or ("남성 타겟" in s and "여성 평균" in s)):
            mm = re.match(r"^(.+?)\s+상품은\s+", s)
            if mm:
                return re.sub(r"\\s+상품$", "", _short_product_name(mm.group(1))) + " 성별 타겟 적합도"

        # 타겟 비교
        mt = re.match(r"^(.+?)(?:은|는)\s+(?:남성|여성)\d{4}", s)
        if mt:
            return re.sub(r"\\s+상품$", "", _short_product_name(mt.group(1))) + " 타겟 적합도"

        # 저성과 교체 제안: 상품명만 제목으로 추출
        ml = re.match(r"^(.+?)(?:은|는)\s+과거\s+\d+회\s+운영\s+중\s+300만원\s+이상\s+달성\s+이력이\s+없", s)
        if ml:
            return _short_product_name(ml.group(1))

        # 상품 단위 차주/운영 인사이트
        for pat in [r"^(.+?)(?:은|는)\s+금주", r"^(.+?)(?:은|는)\s+과거", r"^(.+?)\s+상품은\s+금주", r"^(.+?)\s+상품은\s+과거"]:
            mm = re.match(pat, s)
            if mm:
                return _short_product_name(mm.group(1))
        return default_title

    def _strip_subject_prefix(fact: str, title: str) -> str:
        f = str(fact or "").strip()
        if title.endswith("상품 교체"):
            return f
        base = title.replace(" 타겟 적합도", "").strip()
        # full title may be shortened; first remove exact title, then generic leading subject up to 조사
        for subj in [base, title]:
            if subj:
                nf = re.sub(rf"^{re.escape(subj)}(?:\s+상품)?(?:은|는|이|가)\s*", "", f, count=1)
                if nf != f:
                    return nf.strip()
        # For long original product names when title was shortened
        if title.endswith("타겟 적합도"):
            f = re.sub(r"^.+?(?:은|는)\s+(?=(?:남성|여성)\d{4})", "", f, count=1)
        elif re.search(r"(?:은|는)\s+(?:금주|과거)", f):
            f = re.sub(r"^.+?(?:은|는)\s+(?=(?:금주|과거))", "", f, count=1)
        return f.strip()

    def _compact_fact(fact: str, title: str) -> str:
        f = _strip_subject_prefix(fact, title)

        if title == "핵심 상품 매출 집중":
            f = re.sub(r"500만원 이상 핵심 상품\s+(\d+)개가", r"편성 건 기준 500만원 이상 핵심 성과 \1건이", f)
            f = re.sub(r"등 상위 상품 중심의 매출 집중도가 높았습니다", "등 상위 상품 중심으로 매출 집중", f)

        if "회차별 주문금액은" in f:
            mm = re.search(r"금주\s+(\d+)회.*?회차별 주문금액은\s+(.+?)으로\s+연속 하락은 확인되지 않았습니다", f)
            if mm:
                amounts = mm.group(2).replace(" → ", "·")
                f = f"금주 {mm.group(1)}회 각각 {amounts} 기록, 반복 편성에도 고성과 유지"

        if title.endswith("타겟 적합도"):
            f = re.sub(r"에서\s+(\d+)회 평균", r" \1회 평균", f)
            f = re.sub(r",\s*500만원 이상\s+(\d+)회 기록,\s*반면", r"·500만원 이상 \1회, ", f)
            f = re.sub(r"으로 차이가 확인", "으로 차이", f)
            f = re.sub(r"로 차이가 확인", "로 차이", f)
            # 시퀀스형 타겟 근거도 문장형을 줄이고 핵심 수치 중심으로 통일
            f = re.sub(
                r"((?:남성|여성)\d{4})에서 최근 (\d+)회 주문금액이 (.+?)으로 모두 300만원 이상을 유지했고,\s*(\d+)개 SEG에서 운영",
                lambda m: f"{m.group(1)} 최근 {m.group(2)}회 모두 300만원 이상·{m.group(4)}개 SEG 운영",
                f,
            )

        if title == "고성과 상품 × 적합 타겟 조합 강화":
            f = re.sub(r"^(.+?)은\s+", r"\1에서 ", f)
            f = re.sub(r"를 기록$", " 기록", f)

        if title == "카테고리보다 검증 상품 중심 편성":
            f = re.sub(r"^대카테고리 매출은\s*", "", f)
            f = re.sub(r"순으로 구성됐습니다$", "순으로 매출 구성", f)

        if title == "시간대별 편성 조건 검증":
            f = re.sub(
                r"최근\s+(\d+)주\s+중\s+(\d+)주에서\s+(\d{1,2}:\d{2})(?::\d{2})?\s+시간대가\s+SPM\s+최고를\s+기록해\s+시간대\s+우위가\s+반복\s+확인",
                r"최근 \1주 중 \2주에서 \3 SPM 최고 기록",
                f,
            )
        if title.endswith("성별 타겟 적합도"):
            f = re.sub(r"여성 타겟\s+(\d+)회 평균\s+([^,]+),\s*500만원 이상\s+(\d+)회로 남성 평균\s+([^\s]+) 대비\s+([0-9.]+)배 높았고로 효율도 함께 확인", r"여성 \1회 평균 \2·500만원 이상 \3회, 남성 평균 \4로 \5배 차이", f)
            f = re.sub(r"남성 타겟\s+(\d+)회 평균\s+([^,]+),\s*500만원 이상\s+(\d+)회로 여성 평균\s+([^\s]+) 대비\s+([0-9.]+)배 높았고로 효율도 함께 확인", r"남성 \1회 평균 \2·500만원 이상 \3회, 여성 평균 \4로 \5배 차이", f)

        if title == "요일별 편성 조건 검증":
            f = re.sub(
                r"최근\s+(\d+)주\s+중\s+(\d+)주에서\s+(.+?)요일이\s+SPM\s+최고를\s+기록해\s+요일별\s+효율\s+차이가\s+반복\s+확인",
                r"최근 \1주 중 \2주에서 \3요일 SPM 최고 기록",
                f,
            )

        replacements = [
            (r"의 ([0-9.]+)%를 차지해", r"의 \1% 차지,"),
            (r"의 ([0-9.]+)%로 높은 비중을 차지했으나", r"의 \1%를 차지했으나"),
            (r"을 기록했고", " 기록,"),
            (r"를 기록했고", " 기록,"),
            (r"을 기록한 반면", " 기록, "),
            (r"를 기록한 반면", " 기록, "),
            (r"에 그쳤습니다", " 기록"),
            (r"기록$", "기록"),
            (r"확인되지 않았습니다$", "확인되지 않음"),
            (r"높았습니다$", "높음"),
            (r"구성됐습니다$", "구성"),
            (r"상태입니다$", "상태"),
            (r"후보입니다$", "후보"),
            (r"입니다$", ""),
            (r"했습니다$", ""),
            (r"됐습니다$", ""),
            (r"습니다$", ""),
        ]
        for p, r in replacements:
            f = re.sub(p, r, f)
        f = re.sub(r"\s+", " ", f).strip(" ,.")
        return f

    def _compact_action(action: str, title: str, fact: str = "") -> str:
        a = str(action or "").strip().rstrip(".")
        # Generate clean report-style action from semantic patterns rather than suffix replacement.
        if title == "핵심 상품 매출 집중":
            return "검증 상품 재편성과 신규·유사신규 후보 발굴을 병행해 핵심 상품군 확대 필요"
        if title == "시간대별 편성 조건 검증":
            return (
                "해당 시간대의 고성과 회차 상품·타겟·SEG·발송모수 공통 조건을 비교하고, "
                "반복 조합이 확인될 경우 핵심 상품 우선 발송 시간대로 활용 검토"
            )
        if title.endswith("성별 타겟 적합도"):
            if "여성 중심" in a:
                return "여성 중심 편성 후 연령·SEG별 성과를 비교해 세부 타겟 확대 검토"
            if "남성 중심" in a:
                return "남성 중심 편성 후 연령·SEG별 성과를 비교해 세부 타겟 확대 검토"
        if title == "요일별 편성 조건 검증":
            return (
                "해당 요일의 고성과 회차 상품·타겟·SEG·발송모수 공통 조건을 비교하고, "
                "반복 조합이 확인될 경우 핵심 상품 우선 편성 요일로 활용 검토"
            )
        if title == "카테고리보다 검증 상품 중심 편성":
            return (
                "특정 카테고리의 높은 매출 비중을 카테고리 적합도로 단정하지 않고, "
                "카테고리 내 300만원·500만원 이상 반복 달성 상품과 가격·타겟 조건을 중심으로 편성 우선순위 설정 필요"
            )
        if title == "고성과 상품 × 적합 타겟 조합 강화":
            return "반복 성과가 확인된 상품·타겟·SEG 조합을 축적해 재편성 및 미발송 SEG 확대 기준으로 활용 필요"
        if title.endswith("상품별 편차 확대"):
            return (
                "카테고리 자체의 성과보다 개별 상품의 검증 이력·가격 경쟁력·타겟 적합도에 따른 성과 차이를 우선 확인하고 "
                "반복 저성과 상품은 검증 상품 중심으로 교체 편성 필요"
            )
        if title.endswith("상품 교체"):
            return "동일 카테고리 내 과거 300만원 이상 반복 성과가 확인된 검증 상품으로 교체 검토"
        if title.endswith("냉방가전 신규·유사신규 발굴"):
            evidence = f"{fact} {a}".lower()
            if any(k in evidence for k in ("핸디", "손선풍기", "휴대용", "아이스볼트", "에어쿨")):
                return (
                    "단일 사례로 반복성을 단정하기보다 당시 가격대·휴대성·냉각 기능 등 성과 조건을 참고해 "
                    "유사 스펙의 휴대용 냉방가전 신규·유사신규 상품 발굴 및 TEST 검토"
                )
            if any(k in evidence for k in ("에어서큘", "에어써큘", "서큘레이터", "써큘레이터", "3d")):
                return (
                    "단일 사례로 반복성을 단정하기보다 3~5만원대·스탠드형·공기순환·리모컨 등 "
                    "사용 편의성이 명확한 냉방가전 중심으로 신규·유사신규 상품 우선 발굴 및 TEST 검토"
                )
            if "날개없는" in evidence:
                return (
                    "단일 사례로 반복성을 단정하기보다 당시 가격 경쟁력·안전성·공간 활용·조작 편의 등 성과 조건을 참고해 "
                    "유사 특성의 냉방가전 신규·유사신규 상품 발굴 및 TEST 검토"
                )
            return (
                "단일 사례로 반복성을 단정하기보다 당시 가격·핵심 기능·사용 편의 등 실제 성과 조건을 참고해 "
                "유사 냉방가전 신규·유사신규 상품 발굴 및 TEST 검토"
            )
        if title.endswith("우양산 신규·유사신규 발굴"):
            return (
                "장마·폭염 시즌 수요를 고려해 1만원 내외·초경량·휴대성·암막·자동 개폐 등 "
                "기능성이 명확한 우양산 중심으로 신규·유사신규 상품 발굴 및 TEST 검토"
            )
        if title.endswith("타겟 내 반복 성과"):
            return "동일 성별·연령에서 반복 고성과가 확인돼 고성과 SEG 순환 및 미발송 SEG 확대 TEST 가능"

        if title.endswith("타겟 적합도"):
            m = re.search(r"평균매출이\s*([0-9.]+)배\s*높은\s*((?:남성|여성)\d{4})", a)
            if m:
                return f"{m.group(2)} 우선 편성 및 고성과·미발송 SEG 순차 TEST 필요"
            return re.sub(r"(?:하는 것이 적절합니다|할 필요가 있습니다)$", "필요", a)

        # Product recommendation actions
        if "동일 SEG 과다 반복" in a:
            return "최근 고성과 타겟 중심으로 재편성하되 동일 SEG 반복을 피하고 미발송 SEG까지 순차 확대 TEST"
        if "판매 가능 여부" in a and "최신 가격" in a:
            return "판매 가능 여부와 최신 가격 확인 후 유사 조건 유지 시 재편성 검토"
        if "2회 이상 연속 하락" in a:
            return "반복 편성에도 성과가 유지되고 있어 현재 고성과 타겟 적합도와 반복 운영 안정성 확인"
        if "고성과 SEG" in a and "미발송 SEG" in a:
            return re.sub(r"하는 것이 적절합니다$", "검토", a)

        # Safe cleanup only: preserve grammar, no blind '필요/검토' concatenation.
        a = re.sub(r"\s+", " ", a)
        a = re.sub(r"하는 것이 적절합니다$", "검토", a)
        a = re.sub(r"할 필요가 있습니다$", "필요", a)
        a = re.sub(r"하는 것이 좋습니다$", "활용 필요", a)
        return a.strip()

    def _normalize_weekly_bullet(raw, default_title="운영 인사이트"):
        s = re.sub(r"^•\s*", "", str(raw or "").strip())
        if not s:
            return ""

        # Existing structured input
        if " : " in s and " > " in s:
            old_title, rest = s.split(" : ", 1)
            fact, action = rest.split(" > ", 1)
            inferred = _infer_weekly_title(f"{old_title} {fact} {action}", _clean_weekly_title(old_title))
            return f"• {inferred} : {_compact_fact(fact, inferred)} > {_compact_action(action, inferred, fact)}"

        # Sentence-form input: first sentence fact, remaining sentences interpretation/action.
        sentences = [x.strip() for x in re.split(r"(?<=\.)\s+", s) if x.strip()]
        title = _infer_weekly_title(s, default_title)
        fact = sentences[0] if sentences else s
        action = " ".join(sentences[1:]).strip() if len(sentences) > 1 else ""

        # If the first sentence itself contains an explicit transition, preserve it as action source.
        if not action:
            for token in [" 차주에는 ", " 반복 운영에도 ", " 평균매출이 ", " 타겟 자체가 ", " 카테고리 비중만으로 "]:
                if token in fact:
                    fact, action = fact.split(token, 1)
                    action = token.strip() + " " + action
                    break

        return f"• {title} : {_compact_fact(fact, title)}" + (f" > {_compact_action(action, title, fact)}" if action else "")

    def _dedupe_keep_order(items):
        out, seen = [], set()
        for x in items:
            x = str(x or "").strip()
            if not x or x in seen:
                continue
            seen.add(x)
            out.append(x)
        return out

    # V4.5.0 STEP 1: V6 Feature Engine + 전년도 동일 시즌 학습 + Action Plan 보강
    try:
        _v6_features = build_v6_feature_engine(pw, weekly_context_products, _week_end)
        _v6_product_lines, _v6_operation_lines = build_v6_prior_year_insights(_v6_features)
        _v6_actions = build_v6_action_plan(_v6_features)
        product_points.extend(_v6_product_lines)
        op.extend(_v6_operation_lines)
        nxt.extend(_v6_actions)
        st.session_state["v6_weekly_features"] = _v6_features
    except Exception as _v6_exc:
        # V6 보강 로직 오류가 기존 주간 보고서 출력을 차단하지 않도록 격리
        st.session_state["v6_weekly_features"] = pd.DataFrame()
        try:
            print("[V6_FEATURE_ENGINE]", year, week, _v6_exc)
        except Exception:
            pass

    # 기존 엔진이 현재 선택 주차로 계산한 결과만 사용
    _product_raw = [p for x in product_points for p in _split_embedded_bullets(x)]
    dyn_product = [_normalize_weekly_bullet(x, "상품 운영") for x in _product_raw]
    dyn_product = _dedupe_keep_order([x for x in dyn_product if x])

    _op_raw = [p for x in op for p in _split_embedded_bullets(x)]
    dyn_op = [_normalize_weekly_bullet(x, "편성 운영") for x in _op_raw]
    dyn_op = _dedupe_keep_order([x for x in dyn_op if x])

    _next_raw = [p for x in nxt for p in _split_embedded_bullets(x)]
    dyn_next = [_normalize_weekly_bullet(x, "차주 운영") for x in _next_raw]
    dyn_next = _dedupe_keep_order([x for x in dyn_next if x])

    # 신규·유사신규 vs 재편성: 컬럼명과 무관하게 실제 값으로 탐색해 모든 주차 공통 생성
    try:
        labels = _weekly_normalize_operation_labels(pw)
        if labels is not None and "주문금액" in pw.columns:
            new_mask, re_mask = _weekly_operation_masks(labels)
            new_df = pw[new_mask].copy()
            re_df = pw[re_mask].copy()
            if not new_df.empty and not re_df.empty:
                n_amt = pd.to_numeric(new_df["주문금액"], errors="coerce").fillna(0)
                r_amt = pd.to_numeric(re_df["주문금액"], errors="coerce").fillna(0)
                _n_avg = float(n_amt.mean())
                _r_avg = float(r_amt.mean())
                _n_hit = float((n_amt >= 3_000_000).mean()) * 100
                _r_hit = float((r_amt >= 3_000_000).mean()) * 100

                if _n_avg > _r_avg and _n_hit > _r_hit:
                    _op_action = (
                        f"신규·유사신규가 평균매출 {compact_money(_n_avg-_r_avg)} 높고 "
                        f"300만원 이상 성공률도 {_n_hit-_r_hit:.1f}%p 우위 > "
                        "검증 상품 재편성으로 안정적인 매출을 확보하면서 신규·유사신규 TEST를 지속해 차기 핵심 상품군 확대 필요"
                    )
                elif _r_avg > _n_avg and _r_hit > _n_hit:
                    _op_action = (
                        f"재편성이 평균매출 {compact_money(_r_avg-_n_avg)} 높고 "
                        f"300만원 이상 성공률도 {_r_hit-_n_hit:.1f}%p 우위 > "
                        "검증 상품 중심 재편성 비중을 유지하되 신규·유사신규는 선별 TEST해 신규 매출원 발굴 필요"
                    )
                else:
                    _op_action = (
                        "평균매출과 300만원 이상 성공률의 우위 방향이 엇갈려 "
                        "검증 상품 재편성과 신규·유사신규 TEST를 병행하며 추가 데이터 축적 필요"
                    )

                line = (
                    f"• 신규·유사신규 성과 비교 : 신규·유사신규 {len(new_df)}건 평균 {compact_money(_n_avg)}·300만원 이상 비중 {_n_hit:.1f}%, "
                    f"재편성 {len(re_df)}건 평균 {compact_money(_r_avg)}·300만원 이상 비중 {_r_hit:.1f}% > "
                    f"{_op_action}"
                )
                if not any("신규·유사신규 vs 재편성" in x for x in dyn_op):
                    dyn_op.insert(0, line)
    except Exception:
        pass

    # 편성 운영 시사점 fallback:
    # 기존 동적 엔진 결과가 비어 있을 때도 현재 선택 주차 pw 데이터에서만 생성
    if not dyn_op:
        try:
            # 상품구분별 성과 비교
            labels = _weekly_normalize_operation_labels(pw)
            if labels is not None and "주문금액" in pw.columns:
                new_mask, re_mask = _weekly_operation_masks(labels)
                new_df = pw[new_mask]
                re_df = pw[re_mask]
                if not new_df.empty and not re_df.empty:
                    n_avg = float(new_df["주문금액"].mean())
                    r_avg = float(re_df["주문금액"].mean())
                    n_hit = float((new_df["주문금액"] >= 3_000_000).mean()) * 100
                    r_hit = float((re_df["주문금액"] >= 3_000_000).mean()) * 100
                    if n_avg > r_avg and n_hit > r_hit:
                        op_action = (
                            f"신규·유사신규가 평균매출 {compact_money(n_avg-r_avg)} 높고 "
                            f"300만원 이상 성공률도 {n_hit-r_hit:.1f}%p 우위 > "
                            "검증 상품 재편성으로 안정적인 매출을 확보하면서 신규·유사신규 TEST를 지속해 차기 핵심 상품군 확대 필요"
                        )
                    elif r_avg > n_avg and r_hit > n_hit:
                        op_action = (
                            f"재편성이 평균매출 {compact_money(r_avg-n_avg)} 높고 "
                            f"300만원 이상 성공률도 {r_hit-n_hit:.1f}%p 우위 > "
                            "검증 상품 중심 재편성 비중을 유지하되 신규·유사신규는 선별 TEST해 신규 매출원 발굴 필요"
                        )
                    else:
                        op_action = (
                            "평균매출과 300만원 이상 성공률의 우위 방향이 엇갈려 "
                            "검증 상품 재편성과 신규·유사신규 TEST를 병행하며 추가 데이터 축적 필요"
                        )
                    dyn_op.append(
                        f"• 신규·유사신규 성과 비교 : 신규·유사신규 {len(new_df)}건 평균 {compact_money(n_avg)}·300만원 이상 비중 {n_hit:.1f}%, "
                        f"재편성 {len(re_df)}건 평균 {compact_money(r_avg)}·300만원 이상 비중 {r_hit:.1f}% > "
                        f"{op_action}"
                    )
        except Exception:
            pass

        try:
            # 카테고리 구성
            cat_col = first_col(pw, ["대카테고리", "카테고리"])
            if cat_col and "주문금액" in pw.columns and float(pw["주문금액"].sum()) > 0:
                cats = (pw.groupby(cat_col, dropna=False)["주문금액"].sum()
                          .sort_values(ascending=False))
                top = []
                total_amt = float(cats.sum())
                for k, v in cats.head(3).items():
                    if str(k).strip() and str(k).lower() != "nan":
                        top.append(f"{k} {float(v)/total_amt*100:.1f}%")
                if top:
                    dyn_op.append(
                        "• 카테고리별 매출 구성 : " + ", ".join(top) +
                        " 순으로 구성 > 카테고리 비중만으로 우선순위를 정하기보다 과거 고성과 횟수·타겟 적합도·가격 경쟁력을 함께 반영해 편성 필요"
                    )
        except Exception:
            pass

    # 차주 제안은 기존 동적 추천 결과만 정규화.
    # 특정 상품/시즌 사례는 현재 선택 주차의 원래 엔진(nxt)에 존재할 때만 출력됨.
    # 따라서 과거 주차를 선택해도 다른 주차 상품/수치가 섞이지 않음.

    def _merge_next_by_product_key(items):
        """동일 실제 상품 추천을 1개 bullet로 자연스럽게 통합.
        금주성과 > 누적성과 > 시즌성과 순으로 근거를 우선하고,
        액션은 핵심 1~2개만 남긴다.
        """
        standalone = []
        grouped = {}
        order = []

        def _parts(line):
            s = str(line or "").strip()
            body = s[2:] if s.startswith("• ") else s
            if " : " in body:
                title, rest = body.split(" : ", 1)
            else:
                title, rest = body, ""
            if " > " in rest:
                fact, action = rest.split(" > ", 1)
            else:
                fact, action = rest, ""
            return title.strip(), fact.strip(), action.strip()

        def _fact_score(f):
            score = 0
            if "금주" in f: score += 50
            if "누적" in f: score += 30
            if "동시즌" in f: score += 20
            if "최근" in f and "미편성" in f: score += 10
            return score

        def _action_priority(a):
            if "재편성" in a and "SEG" in a: return 50
            if "재편성" in a: return 40
            if "판매 가능 여부" in a: return 30
            if "신규·유사신규" in a: return 20
            return 10

        for line in items:
            s = str(line or "").strip()
            if not s:
                continue

            # 시즌 발굴/카테고리 교체는 별도 축 유지
            if any(k in s for k in ["신규·유사신규 발굴", "상품 교체", "시즌 재운영"]):
                standalone.append(s)
                continue

            key = _weekly_recommendation_product_key(s, weekly_context_products)
            if not key:
                standalone.append(s)
                continue

            title, fact, action = _parts(s)
            if key not in grouped:
                grouped[key] = {"title": title, "facts": [], "actions": []}
                order.append(key)
            if fact and fact not in grouped[key]["facts"]:
                grouped[key]["facts"].append(fact)
            if action:
                for part in [x.strip() for x in action.split(" / ") if x.strip()]:
                    if part not in grouped[key]["actions"]:
                        grouped[key]["actions"].append(part)

        merged = []
        for key in order:
            g = grouped[key]
            facts = sorted(g["facts"], key=_fact_score, reverse=True)

            # 핵심 fact 1개 + 보조 fact 최대 1개만 사용
            selected_facts = []
            for f in facts:
                if not selected_facts:
                    selected_facts.append(f)
                    continue
                # 기준 혼선을 막기 위해 "과거 N회"와 "누적 N회"를 동시에 길게 쓰지 않음
                if ("누적" in selected_facts[0] and "과거 " in f) or ("과거 " in selected_facts[0] and "누적" in f):
                    continue
                if f not in selected_facts[0]:
                    selected_facts.append(f)
                if len(selected_facts) >= 2:
                    break

            fact = ", ".join(selected_facts)

            # 현재주차 성과/누적성과가 존재하면 장기 미편성·판매가능 여부 액션은 제외
            _has_current_fact = any(("금주" in f or "누적" in f) for f in selected_facts)
            _candidate_actions = list(g["actions"])
            if _has_current_fact:
                _candidate_actions = [
                    a for a in _candidate_actions
                    if not any(k in a for k in ["최근 ", "미편성", "판매 가능 여부", "최신 가격 확인"])
                ]

            # 액션은 우선순위 상위 2개까지만
            actions = sorted(_candidate_actions, key=_action_priority, reverse=True)
            selected_actions = []
            for a in actions:
                if any(a in x or x in a for x in selected_actions):
                    continue
                selected_actions.append(a)
                if len(selected_actions) >= 2:
                    break

            action = " / ".join(selected_actions)
            merged.append(f"• {g['title']} : {fact}" + (f" > {action}" if action else ""))

        return merged + standalone

    dyn_next = _merge_next_by_product_key(dyn_next)


    # Final guard: 보수적 포매터.
    # 정상 숫자/브랜드/타겟/상품명은 절대 정규식 캡처로 치환하지 않는다.
    def _final_clean(items):
        out = []
        for raw in items:
            s = str(raw or "").strip()

            # 과거 잘못된 backreference/escape 리터럴만 제거
            s = s.replace("\\ >", " > ")
            s = s.replace("\\>", ">")

            # 명확한 오타만 교정
            fixed = {
                "활용활용 필요": "활용 필요",
                "검토검토": "검토",
                "검토필요": "검토 필요",
                "TEST검토": "TEST 검토",
                "편성검토": "편성 검토",
                "분산필요": "분산 필요",
                "적용검토": "적용 검토",
                "교체검토": "교체 검토",
                "확장검토": "확장 검토",
                "확인검토": "확인 검토",
                "피검토": "피하고 미발송 SEG 확대 TEST 검토",
                ",,": ",",
                "..": ".",
            }
            for a, b in fixed.items():
                s = s.replace(a, b)

            # 문장형 종결만 안전하게 압축
            s = s.replace("를 기록", " 기록")
            s = s.replace("을 기록", " 기록")
            s = s.replace("상태입니다", "상태")
            s = s.replace("후보입니다", "후보")
            s = s.replace("고성과 사례이며", "고성과 사례,")
            s = s.replace("운영했습니다", "운영")
            s = s.replace("병행할 수 있습니다", "병행 가능")
            s = s.replace("순으로 구성됐습니다", "순으로 매출 구성")
            s = s.replace("운영 확대를 검토할 수 있습니다", "운영 확대 검토")

            # 누적/과거 기준이 함께 쓰이면 과거 기준을 명확히 표시
            if "누적 " in s and re.search(r"과거 \d+회", s):
                s = re.sub(r"과거 (\d+)회", r"금주 제외 과거 \1회", s)

            # 제목 표현 통일
            s = re.sub(r"^(•\s+.+?)\s+상품\s+타겟 적합도\s*:", r"\1 타겟 적합도 :", s)
            s = re.sub(r"^(•\s+.+?)\s+상품\s+성별 타겟 적합도\s*:", r"\1 성별 타겟 적합도 :", s)
            s = s.replace("고성과 사례,,", "고성과 사례,")
            s = s.replace("유지했고했습니다", "유지")
            s = s.replace("확인 검토", "확인 필요")
            s = re.sub(r"\s+상품\s+타겟 적합도\s*:", " 타겟 적합도 :", s)
            s = re.sub(r"\s+상품\s+성별 타겟 적합도\s*:", " 성별 타겟 적합도 :", s)

            # 구분자/공백만 정규화. 앞뒤 텍스트 내용은 보존.
            s = re.sub(r"\s*>\s*", " > ", s)
            s = re.sub(r"[ \t]+", " ", s)
            s = s.strip()

            # 줄 시작에 잘못 남은 액션 구분자 제거
            s = re.sub(r"^•\s*>\s*", "• ", s)
            s = re.sub(r"^>\s*", "", s)

            out.append(s)
        return out

    dyn_product = _final_clean(dyn_product)
    dyn_op = _final_clean(dyn_op)
    dyn_next = _final_clean(dyn_next)

    # 통합 엔진 회귀 검증 + 자동 복구
    def _weekly_validate_and_repair(items):
        repaired = []
        for raw in items:
            s = str(raw or "").strip()

            # 비정상 토큰이 있는 bullet은 안전하게 제거/복구
            s = s.replace("\\1", "")
            s = s.replace("\\ >", " > ")
            s = re.sub(r"^•\s*>\s*", "• ", s)

            # 숫자/타겟/시간대가 이미 유실된 형태는 신뢰할 수 없으므로 해당 bullet 제외
            corrupt = any([
                re.search(r"의\s*>\s*%", s),
                re.search(r"(?:남성|여성)\d{4}\s*>\s*회", s),
                re.search(r"최근\s+\d+주\s+중\s+\d+주에서\s*>\s*SPM", s),
                re.search(r":\s*>\s*에서", s),
            ])
            if corrupt:
                continue

            repaired.append(s)
        return repaired

    # 결측 타겟/nan 문장 제거
    dyn_product = [x for x in dyn_product if not re.search(r"\bnan(?:에서|\s|$)", str(x), flags=re.I)]
    dyn_product = _weekly_validate_and_repair(dyn_product)
    dyn_op = _weekly_validate_and_repair(dyn_op)
    dyn_next = _weekly_validate_and_repair(dyn_next)

    def _apply_weekly_display_names(items):
        """최종 렌더 직전 원본 상품명을 공통 축약명으로 치환.
        원본 데이터/집계키에는 영향 없음.
        """
        if weekly_context_products is None or weekly_context_products.empty:
            return items
        pcol = _weekly_product_col(weekly_context_products)
        if not pcol:
            return items

        names = (
            weekly_context_products[pcol]
            .dropna().astype(str).drop_duplicates()
            .sort_values(key=lambda s: s.str.len(), ascending=False)
            .tolist()
        )

        out = []
        for line in items:
            s = str(line or "")
            for raw in names:
                short = _weekly_short_display_name(raw)
                if raw and short and raw != short and raw in s:
                    s = s.replace(raw, short)
            # 축약 후 "상품" 중복 표현 정리
            s = re.sub(r"(\S)\s+상품\s+:", r"\1 :", s)
            s = re.sub(r"\s+", " ", s).strip()
            out.append(s)
        return out

    dyn_product = _apply_weekly_display_names(dyn_product)
    dyn_op = _apply_weekly_display_names(dyn_op)
    dyn_next = _apply_weekly_display_names(dyn_next)

    # 섹션이 비면 현재 선택 주차 데이터만으로 안전 fallback 생성
    if not dyn_product:
        dyn_product = [
            "• 상품 성과 점검 : 금주 상품별 주문금액 분포를 기준으로 핵심·저성과 상품을 재확인 > "
            "회차별 실적과 과거 이력을 함께 비교해 재편성 우선순위 설정 필요"
        ]
    if not dyn_op:
        dyn_op = [
            "• 편성 조건 점검 : 금주 타겟·카테고리·요일·시간대별 성과를 기준으로 편성 효율 확인 > "
            "반복 고성과 조건이 확인되는 조합 중심으로 다음 편성 TEST 필요"
        ]

    def _lock_final_weekly_style(items):
        out = []
        for raw in items:
            s = str(raw or "").strip()
            if not s:
                continue
            s = re.sub(r"^(재편성|조건 개선 후 재TEST|교체|신규·유사신규 발굴)\s*:\s*", "", s)
            if " 타겟 적합도 :" in s and "최근 " in s and "SEG" in s and " 평균 " not in s and "반면" not in s:
                s = s.replace(" 타겟 적합도 :", " 타겟 내 반복 성과 :", 1)
            s = re.sub(r"^•\s*", "", s).strip()
            s = s.replace(",,", ",")
            s = re.sub(r"\s+", " ", s).strip()
            out.append("• " + s)
        return out

    dyn_product = _lock_final_weekly_style(dyn_product)
    dyn_op = _lock_final_weekly_style(dyn_op)
    dyn_next = _lock_final_weekly_style(dyn_next)

    # V4.4.64: ONLY weekly product/category insight lines receive report-tone normalization.
    # Target-fit, new-vs-repeat, weekday/time, and next-week recommendation lines remain untouched.
    dyn_product = [_v4464_weekly_category_line(x) for x in dyn_product]
    dyn_op = [_v4464_weekly_category_line(x) for x in dyn_op]

    def _weekly_next_priority(line):
        s = str(line or "")
        if "금주 " in s and "차주 재편성 우선 후보" in s:
            return (10, s)
        if "미편성 상태" in s or "판매 가능 여부" in s:
            return (20, s)
        if "반복 부진" in s or "교체 검토" in s:
            return (30, s)
        if "신규·유사신규 발굴" in s:
            return (40, s)
        return (25, s)

    dyn_next = _v4468_guard_season_conflicts(dyn_next, weekly_context_products, _week_end)
    dyn_next = _v4468_ensure_recommendation_action(dyn_next)

    dyn_product = [
        _v4468_naturalize_report_text(_v4468_compact_report_text(x))
        for x in dyn_product
    ]
    dyn_op = [
        _v4468_naturalize_report_text(_v4468_compact_report_text(x))
        for x in dyn_op
    ]
    dyn_next = [
        _v4468_naturalize_report_text(_v4468_compact_report_text(x))
        for x in dyn_next
    ]

    def _v451_product_amount_name(name, amount) -> str:
        """주간 보고서에서 상품명 뒤에 실제 주문금액을 표시합니다."""
        label = _weekly_short_display_name(name)
        value = pd.to_numeric(pd.Series([amount]), errors="coerce").fillna(0).iloc[0]
        return f"{label}({compact_money(value)})"

    def _v451_arrow_report_style(line: str) -> str:
        """문장형 인사이트를 근거 → 해석 구조로 통일하고 종결 마침표를 제거합니다.

        금액/비율의 소수점은 건드리지 않고, 문장 경계의 마침표만 변환합니다.
        """
        s = str(line or "").strip()
        if not s:
            return s
        # 기존 보고서 연결기호 통일
        s = re.sub(r"\s*>\s*", " → ", s)
        # 문장 사이 마침표만 화살표로 연결 (숫자 소수점 제외)
        s = re.sub(r"(?<=[가-힣A-Za-z)])\.\s+(?=[가-힣A-Za-z0-9])", " → ", s)
        s = re.sub(r"(?<=[)])\.\s+(?=[가-힣A-Za-z0-9])", " → ", s)
        # 최종 종결부호 제거
        s = re.sub(r"[.]$", "", s).strip()
        # 중복 화살표/공백 정리
        s = re.sub(r"(?:\s*→\s*){2,}", " → ", s)
        return s

    def _v4470_final_report_tone_guard(line: str) -> str:
        """Final weekly render guard: normalize only sentence endings; preserve facts/numbers/actions."""
        s = str(line or "").strip()
        if not s:
            return s
        replacements = [
            (r"적절합니다\.?$", "적절"),
            (r"가능합니다\.?$", "가능"),
            (r"필요합니다\.?$", "필요"),
            (r"검토할 수 있습니다\.?$", "검토 가능"),
            (r"확인됩니다\.?$", "확인"),
            (r"판단됩니다\.?$", "판단"),
            (r"예상됩니다\.?$", "예상"),
        ]
        parts = re.split(r"(\s*>\s*)", s)
        for i in range(0, len(parts), 2):
            seg = parts[i].rstrip()
            for pat, repl in replacements:
                new_seg = re.sub(pat, repl, seg)
                if new_seg != seg:
                    seg = new_seg
                    break
            parts[i] = seg
        return "".join(parts)

    dyn_product = [_v451_arrow_report_style(_v4470_final_report_tone_guard(x)) for x in dyn_product]
    dyn_op = [_v451_arrow_report_style(_v4470_final_report_tone_guard(x)) for x in dyn_op]
    dyn_next = [_v451_arrow_report_style(_v4470_final_report_tone_guard(x)) for x in dyn_next]

    dyn_next = sorted(dyn_next, key=_weekly_next_priority)

    def _build_numbered_next_week_section(items, pw, products_all, week_end):
        """차주 운영 제안을 ①~⑤ 실행 축으로 표준화한다.
        기존 동적 추천을 우선 활용하고, 비어 있는 축만 현재 선택 주차 데이터로 보완한다.
        """
        buckets = {
            "핵심상품 재편성 확대": [],
            "신규 핵심상품 검증 확대": [],
            "가격 전략 차별화": [],
            "저성과 상품 교체": [],
            "시즌 상품 선제 확보": [],
        }

        def _body(line):
            return re.sub(r"^•\s*", "", str(line or "").strip())

        for raw in items:
            text = _body(raw)
            if not text:
                continue
            if any(k in text for k in ["신규·유사신규 발굴", "시즌", "냉방", "우양산", "장마", "폭염"]):
                key = "시즌 상품 선제 확보"
            elif any(k in text for k in ["교체", "반복 부진", "100만원 미만", "저성과"]):
                key = "저성과 상품 교체"
            elif any(k in text for k in ["가격", "최저가", "혜택가", "가격대"]):
                key = "가격 전략 차별화"
            elif any(k in text for k in ["신규 첫", "신규 핵심", "신규·유사신규", "첫 TEST"]):
                key = "신규 핵심상품 검증 확대"
            else:
                key = "핵심상품 재편성 확대"
            if text not in buckets[key]:
                buckets[key].append(text)

        # 현재주차 핵심상품 기반 보완
        try:
            core = _weekly_current_core_rows(pw)
            if not core.empty:
                core = core.assign(_amt=pd.to_numeric(core["주문금액"], errors="coerce").fillna(0))
                core_sum = (
                    core.groupby("상품명", as_index=False)["_amt"].sum()
                    .sort_values("_amt", ascending=False)
                    .head(3)
                )
                names = [
                    _v451_product_amount_name(r["상품명"], r["_amt"])
                    for _, r in core_sum.iterrows()
                ]
                if names and not buckets["핵심상품 재편성 확대"]:
                    buckets["핵심상품 재편성 확대"].append(
                        f"{'·'.join(names)} 중심 재편성 유지"
                    )
                    buckets["핵심상품 재편성 확대"].append(
                        "고성과 타겟·SEG 순환 운영 및 미발송 SEG 우선 확대 TEST"
                    )
        except Exception:
            pass

        # 신규/유사신규 중 핵심 진입 상품 기반 보완
        try:
            labels = _weekly_normalize_operation_labels(pw)
            if labels is not None:
                new_mask, _ = _weekly_operation_masks(labels)
                new_core = pw[new_mask & (pd.to_numeric(pw["주문금액"], errors="coerce").fillna(0) >= 5_000_000)]
                new_core = new_core.assign(_amt=pd.to_numeric(new_core["주문금액"], errors="coerce").fillna(0))
                new_core_sum = (
                    new_core.groupby("상품명", as_index=False)["_amt"].sum()
                    .sort_values("_amt", ascending=False)
                    .head(3)
                )
                names = [
                    _v451_product_amount_name(r["상품명"], r["_amt"])
                    for _, r in new_core_sum.iterrows()
                ]
                if names and not buckets["신규 핵심상품 검증 확대"]:
                    buckets["신규 핵심상품 검증 확대"].append(
                        f"{', '.join(names)} 신규 첫 운영 핵심상품 기준 달성 → 우선 재편성"
                    )
                    buckets["신규 핵심상품 검증 확대"].append(
                        "추가 타겟 및 SEG 확대를 통한 성과 재현 여부 검증"
                    )
        except Exception:
            pass

        # 가격 전략 축은 실제 가격 관련 추천이 없을 때 원칙형 보완
        if not buckets["가격 전략 차별화"]:
            buckets["가격 전략 차별화"].extend([
                "가격 민감형 상품은 발송일 비교 최저가 확보 후 재편성",
                "가격 영향이 제한적인 상품은 타겟 및 SEG 확대 중심 운영",
            ])

        # 저성과 상품명 기반 보완
        try:
            poor = (pw.groupby("상품명", as_index=False)["주문금액"].sum())
            poor = poor[poor["주문금액"] < 1_000_000].sort_values("주문금액")
            names = [_weekly_short_display_name(x) for x in poor["상품명"].astype(str).head(3)]
            if names and not buckets["저성과 상품 교체"]:
                buckets["저성과 상품 교체"].append(
                    f"{'·'.join(names)} 등 반복 저성과 상품은 동일 카테고리 내 검증 상품으로 교체"
                )
                buckets["저성과 상품 교체"].append(
                    "반복 저성과 상품 비중 축소를 통한 편성 효율 개선"
                )
        except Exception:
            pass

        # 반복 저성과 상품은 실제 누적 회차별 주문금액을 상품명 뒤에 표시해 교체 근거를 명확히 제시
        try:
            _hist = products_all.copy()
            _hist_dates = pd.to_datetime(_hist.get("_date"), errors="coerce")
            _current_names = set(pw["상품명"].dropna().astype(str))
            _poor_items = []
            for _pname, _rows in _hist[_hist_dates.notna() & (_hist_dates <= week_end)].groupby("상품명"):
                _pname = str(_pname)
                if _pname not in _current_names:
                    continue
                _rows = _rows.assign(_dt=pd.to_datetime(_rows["_date"], errors="coerce")).sort_values("_dt")
                _vals = pd.to_numeric(_rows["주문금액"], errors="coerce").fillna(0)
                if len(_vals) < 2 or int((_vals >= 3_000_000).sum()) > 0:
                    continue
                _amount_text = " / ".join(compact_money(v) for v in _vals.tolist())
                _week_amount = float(pd.to_numeric(
                    pw.loc[pw["상품명"].astype(str).eq(_pname), "주문금액"], errors="coerce"
                ).fillna(0).sum())
                _poor_items.append((_week_amount, f"{_weekly_short_display_name(_pname)}({_amount_text})"))

            if _poor_items:
                _poor_items = sorted(_poor_items, key=lambda x: x[0])[:3]
                _poor_names = ", ".join(item[1] for item in _poor_items)
                buckets["저성과 상품 교체"] = [
                    f"{_poor_names} 등 반복 운영 대비 성과가 제한적인 상품은 편성 우선순위를 조정하고 동일 카테고리 내 검증 상품으로 교체 검토"
                ]
        except Exception:
            pass

        # 시즌 축: 기존 근거 우선, 여름철에는 데이터 기반 탐색 조건을 명시
        if not buckets["시즌 상품 선제 확보"]:
            month = _weekly_selected_month(pw, week_end)
            if month in [6, 7, 8]:
                buckets["시즌 상품 선제 확보"].extend([
                    "냉방가전·우양산 중심 신규·유사신규 상품 확대",
                    "발굴 조건 : 전년도 동일 시즌 고성과 가격대 / 핵심 기능 / 상품 구성 / 고성과 타겟 / SEG",
                ])
            else:
                buckets["시즌 상품 선제 확보"].extend([
                    "선택 주차의 계절 수요와 전년도 동일 시즌 고성과 상품을 기준으로 신규·유사신규 후보 확대",
                    "발굴 조건 : 고성과 가격대 / 핵심 기능 / 상품 구성 / 고성과 타겟 / 운영 시기",
                ])

        lines = []
        for idx, (title, values) in enumerate(buckets.items(), start=1):
            # 의미가 유사한 문장을 제거하고 항목당 최대 2개 실행안 유지
            clean, seen = [], set()
            for value in values:
                v = re.sub(r"^•\s*", "", str(value or "").strip())
                if not v or v in seen:
                    continue
                seen.add(v)
                clean.append(v)
                if len(clean) >= 2:
                    break
            if not clean:
                continue
            lines.append(f"{chr(0x245F + idx)} {title}")
            lines.extend(f"• {v}" for v in clean)
            if idx < 5:
                lines.append("")
        return lines

    # V4.6 FINAL WEEKLY FORMAT
    # - 주간 실적 요약 KPI 3줄은 기존 상세형을 그대로 유지
    # - KPI 아래에는 수치 변화 + 원인 해석형 종합 1줄만 노출
    # - 상품/편성 시사점 각 최대 3개, 차주 운영 제안 4개 축으로 고정
    try:
        if not prev_sw.empty:
            _summary_interpretation = _weekly_build_summary_interpretation(
                pw=pw, prev_pw=prev_pw,
                send_runs=send_runs, prev_send_runs=prev_send_runs,
                send_count=send_count, prev_send_count=psend,
                order_count=order_count, prev_order_count=porders,
                qty=qty, prev_qty=pqty,
                amount=amount, prev_amount=pamount,
                ctr=ctr, prev_ctr=pctr,
                cvr=cvr, prev_cvr=pcvr,
                aov=aov, prev_aov=paov,
                spm=spm, prev_spm=pspm,
            )
            summary = summary[:3] + [_summary_interpretation]
        else:
            summary = summary[:3] + [": 전주 비교 데이터가 없어 금주 실적 기준으로 상품·타겟별 매출 기여도 확인"]

        dyn_product, dyn_op, numbered_next = _weekly_build_final_compact_sections(
            week, year, pw, sw, weekly_context_products, sends_all, _week_end
        )
    except Exception as _compact_exc:
        # 최종 표시 전용 로직이 실패해도 기존 주간 엔진 결과는 유지
        try:
            print("[WEEKLY_FINAL_COMPACT_FALLBACK]", year, week, type(_compact_exc).__name__, str(_compact_exc))
        except Exception:
            pass
        numbered_next = _build_numbered_next_week_section(dyn_next, pw, weekly_context_products, _week_end)
        summary = summary[:4]

    summary = [_v451_arrow_report_style(x) if str(x).lstrip().startswith(":") else re.sub(r"[.]$", "", str(x).strip()) for x in summary]
    numbered_next = [_v451_arrow_report_style(x) for x in numbered_next]

    _final_report = "\n\n".join([
        _weekly_section_join("■ 주간 실적 요약", summary),
        _weekly_section_join("■ 상품 운영 시사점", dyn_product),
        _weekly_section_join("■ 편성 운영 시사점", dyn_op),
        _weekly_section_join("■ 차주 운영 제안", numbered_next),
    ])

    # 최종 표시명 적용 이후 실제 사용자에게 보여질 문자열 기준 검증
    _quality_issues = _safe_weekly_quality_check(_final_report)
    if _quality_issues:
        try:
            print("[WEEKLY_OUTPUT_QUALITY]", year, week, _quality_issues)
        except Exception:
            pass

    return _final_report

APP_DIR = Path(__file__).resolve().parent
IMAGE_DIR = APP_DIR / "images"

def daily_asset_key(date_value, time_value="", slot_index: int | None = None) -> str:
    """일일실적 이미지 키를 YYYYMMDD_01, _02, _03 ... 형태로 생성합니다.

    slot_index가 있으면 선택일의 실제 발송 순서를 그대로 사용합니다.
    과거 호출 호환을 위해 slot_index가 없을 때만 오전/오후 기반 01/02 규칙을 fallback으로 사용합니다.
    """
    dt = pd.to_datetime(date_value, errors="coerce")
    if pd.isna(dt):
        return ""

    if slot_index is not None:
        try:
            slot_num = int(slot_index)
        except (TypeError, ValueError):
            slot_num = 0
        if slot_num > 0:
            return f"{dt:%Y%m%d}_{slot_num:02d}"

    time_text = str(time_value).strip()
    if time_text.startswith("10") or "오전" in time_text or time_text in ["1", "01"]:
        slot = "01"
    elif time_text.startswith("16") or time_text.startswith("17") or "오후" in time_text or time_text in ["2", "02"]:
        slot = "02"
    else:
        parsed = pd.to_datetime(time_text, errors="coerce")
        if pd.notna(parsed):
            slot = "01" if parsed.hour < 12 else "02"
        else:
            return ""
    return f"{dt:%Y%m%d}_{slot}"


def _daily_image_natural_key(path: Path):
    """파일명의 숫자를 숫자 순서대로 정렬해 1, 2, 10 순서를 보장합니다."""
    parts = re.split(r"(\d+)", path.stem.lower())
    return tuple(int(part) if part.isdigit() else part for part in parts)


def find_daily_images(asset_key: str) -> list[Path]:
    """실제 발송일과 시간순 슬롯키에 연결된 모든 이미지를 반환합니다.

    예: 20260819_03.jpg / 20260819_03_01.jpg / 20260819_03_02.jpg
    """
    if not IMAGE_DIR.exists():
        return []

    valid_suffixes = {".jpg", ".jpeg", ".png", ".webp"}
    image_files = [
        path for path in IMAGE_DIR.iterdir()
        if path.is_file() and path.suffix.lower() in valid_suffixes
    ]

    asset_key = str(asset_key or "").strip()
    if asset_key:
        key_matches = [
            path for path in image_files
            if path.stem == asset_key
            or path.stem.startswith(asset_key + "_")
            or path.stem.startswith(asset_key + "-")
        ]
        if key_matches:
            return sorted(key_matches, key=_daily_image_natural_key)

    return []

def clean_mms_message(value) -> str:
    """앞뒤 큰따옴표만 제거하고 내부 줄바꿈은 그대로 유지합니다."""
    if value is None or pd.isna(value):
        return ""

    text_value = str(value)
    stripped = text_value.strip()

    if len(stripped) >= 2 and stripped.startswith('"') and stripped.endswith('"'):
        stripped = stripped[1:-1]

    return stripped.strip("\r\n")


def extract_mms_message(
    matched: pd.DataFrame,
    send_row: pd.Series,
    messages_df: pd.DataFrame | None = None,
) -> str:
    """문구 시트의 발송일+시간대를 기준으로 MMS 문구를 연결합니다."""
    candidate_cols = ["MMS문구", "MMS 문구", "발송문구", "문구"]
    material = str(send_row.get("소재", "") or "").strip()
    send_time = _daily_row_time(send_row)

    # 소재 시트의 실제 발송일을 최우선으로 사용합니다.
    date_key = ""
    send_date = pd.to_datetime(send_row.get("_date"), errors="coerce")
    if pd.notna(send_date):
        date_key = pd.Timestamp(send_date).strftime("%Y-%m-%d")
    elif isinstance(matched, pd.DataFrame) and not matched.empty:
        if "_date" in matched.columns:
            dt = pd.to_datetime(matched["_date"].iloc[0], errors="coerce")
            if pd.notna(dt):
                date_key = dt.strftime("%Y-%m-%d")

    if messages_df is not None and not messages_df.empty and date_key and send_time:
        work = messages_df.copy()

        # 문구 시트 발송일 + 시간대를 모두 정확히 일치시킵니다.
        if "_msg_date" in work.columns and date_key:
            work = work[work["_msg_date"].astype(str).eq(date_key)]

        if "_msg_time" in work.columns and send_time:
            work = work[work["_msg_time"].map(_v4482_time_key).eq(send_time)]

        if "_msg_material" in work.columns and material:
            cur = work[work["_msg_material"].fillna("").astype(str).str.strip().eq(material)]
            if not cur.empty:
                work = cur

        if not work.empty and "MMS문구" in work.columns:
            vals = [clean_mms_message(v) for v in work["MMS문구"].tolist()]
            vals = [v for v in vals if v]
            if vals:
                return vals[-1]

    # 과거 파일 호환: 각 로우에 문구가 직접 들어 있는 경우만 보조 사용합니다.
    for col in candidate_cols:
        if isinstance(matched, pd.DataFrame) and col in matched.columns:
            for value in matched[col].tolist():
                cleaned = clean_mms_message(value)
                if cleaned:
                    return cleaned

    # 4. 발송 로우 자체 문구
    for col in candidate_cols:
        if col in send_row.index:
            cleaned = clean_mms_message(send_row.get(col))
            if cleaned:
                return cleaned

    return ""

def extract_daily_send_message_bundle(
    messages_df: pd.DataFrame | None,
    matched: pd.DataFrame,
    send_rows_df: pd.DataFrame,
    selected_date,
    time_value: str,
    material: str = "",
) -> dict:
    """발송일·시간으로 MMS 문구와 RCS 카드 1/2/3 문구를 독립적으로 연결.

    새 문구 시트는 소재 구분 없이 한 시각에 MMS+RCS가 같이 들어올 수 있으므로
    소재명이 다르다는 이유로 다른 발송 유형의 문구를 버리지 않습니다.
    """
    result = {"MMS문구": "", "MMS캠페인명": "", "RCS캠페인명": "",
              "RCS문구1": "", "RCS문구2": "", "RCS문구3": "", "_diagnostic": ""}
    date_key = _message_date_key(selected_date)
    time_key = _message_time_key(time_value)
    work = messages_df.copy() if isinstance(messages_df, pd.DataFrame) else pd.DataFrame()
    if work.empty:
        result["_diagnostic"] = "문구 시트가 비어 있거나 연결되지 않았습니다. 구글시트 새로고침과 '문구' 탭을 확인해주세요."
        return result
    if not {"_msg_date", "_msg_time", "MMS문구", "RCS문구1", "RCS문구2", "RCS문구3"}.issubset(work.columns):
        work = normalize_message(work)
    if work.empty:
        result["_diagnostic"] = "문구 시트의 발송일·시간대·MMS문구·RCS문구1~3 열을 인식하지 못했습니다."
        return result
    day_rows = work.loc[work["_msg_date"].astype(str).eq(date_key)].copy()
    if day_rows.empty:
        result["_diagnostic"] = f"문구 시트에 {date_key} 날짜의 문구가 없습니다."
        return result
    work = day_rows.loc[day_rows["_msg_time"].map(_message_time_key).eq(time_key)].copy()
    if work.empty:
        # 원본 시간대가 비어 있는 단일 시각 데이터만 안전하게 복원합니다.
        distinct_times = day_rows["_msg_time"].dropna().astype(str).unique().tolist()
        if len(distinct_times) == 1 and distinct_times[0] == "":
            work = day_rows.copy()
        else:
            readable = ", ".join(t for t in distinct_times if t) or "없음"
            result["_diagnostic"] = (
                f"문구 시트에서 {date_key} {time_key} 문구를 찾지 못했습니다. "
                f"문구 시트에 등록된 시간대: {readable}"
            )
            return result

    send_campaigns = set()
    if isinstance(send_rows_df, pd.DataFrame) and not send_rows_df.empty:
        campaign_col = first_col(send_rows_df, ["캠페인명", "캠페인"])
        if campaign_col:
            send_campaigns = {
                str(v).strip().casefold()
                for v in send_rows_df[campaign_col].dropna()
                if str(v).strip()
            }

    def choose_rows(content_cols: list[str], campaign_col: str) -> pd.DataFrame:
        # 소재 구분은 MMS/RCS 병행 발송 시 달라질 수 있어서 종류별로 후보를 각각 확보합니다.
        candidates = work.loc[work[content_cols].fillna("").astype(str).ne("").any(axis=1)].copy()
        if candidates.empty:
            return candidates
        if send_campaigns and campaign_col in candidates.columns:
            names = candidates[campaign_col].fillna("").astype(str).str.strip().str.casefold()
            exact = candidates.loc[names.isin(send_campaigns)]
            if not exact.empty:
                return exact
        if material and "_msg_material" in candidates.columns:
            names = candidates["_msg_material"].fillna("").astype(str).str.strip()
            # 소재가 정확히 들어 있는 행에서만 사용하되, 병행 발송의 다른 채널 문구가
            # 소재 미일치라는 이유로 잘리지 않도록 단일 후보는 그대로 보존합니다.
            material_match = candidates.loc[names.eq(str(material).strip())]
            if not material_match.empty:
                return material_match
        return candidates

    mms_rows = choose_rows(["MMS문구"], "MMS캠페인명")
    if not mms_rows.empty:
        distinct_mms = [v for v in dict.fromkeys(
            clean_mms_message(v) for v in mms_rows["MMS문구"].tolist()
        ) if v]
        if len(distinct_mms) == 1:
            result["MMS문구"] = distinct_mms[0]
            result["MMS캠페인명"] = clean_mms_message(mms_rows.iloc[-1].get("MMS캠페인명"))
        elif len(distinct_mms) > 1:
            result["_diagnostic"] = "동일 시간대에 서로 다른 MMS 문구가 여러 개 있어 캠페인명 확인이 필요합니다."

    rcs_rows = choose_rows(["RCS문구1", "RCS문구2", "RCS문구3"], "RCS캠페인명")
    if not rcs_rows.empty:
        for col in ["RCS문구1", "RCS문구2", "RCS문구3"]:
            values = [v for v in dict.fromkeys(
                clean_mms_message(v) for v in rcs_rows[col].tolist()
            ) if v]
            if len(values) == 1:
                result[col] = values[0]
            elif len(values) > 1:
                result["_diagnostic"] = (
                    f"동일 시간대 {col}가 여러 개입니다. RCS 캠페인명을 확인해주세요."
                )
        result["RCS캠페인명"] = clean_mms_message(rcs_rows.iloc[-1].get("RCS캠페인명"))

    if not result["MMS문구"] and isinstance(send_rows_df, pd.DataFrame) and not send_rows_df.empty:
        # 구형 소재 RAW에 직접 입력된 MMS 문구는 보조 경로로만 사용합니다.
        candidate_col = first_col(send_rows_df, ["MMS문구", "MMS 문구"])
        if candidate_col:
            values = [clean_mms_message(v) for v in send_rows_df[candidate_col].tolist()]
            result["MMS문구"] = next((v for v in values if v), "")
    if not any(result[name] for name in ["MMS문구", "RCS문구1", "RCS문구2", "RCS문구3"]):
        if not result["_diagnostic"]:
            result["_diagnostic"] = "해당 발송일·시간대의 MMS/RCS 문구가 비어 있습니다."
    return result


def daily_send_message_pages(bundle: dict) -> list[tuple[str, str]]:
    """일일실적 문구를 MMS 1개 + RCS 카드별 1개씩 페이지로 구성합니다."""
    pages = []
    mms = str(bundle.get("MMS문구", "") or "").strip()
    if mms:
        pages.append(("MMS 문구", mms))
    for i in range(1, 4):
        rcs = str(bundle.get(f"RCS문구{i}", "") or "").strip()
        if rcs:
            pages.append((f"RCS 카드 {i} 문구", rcs))
    return pages


def daily_message_index_for_image(bundle: dict, image_index: int, image_count: int) -> int:
    """이미지 수에 맞는 문구 페이지 선택 (3장의 RCS 이미지 + MMS 문구 예외 포함)."""
    pages = daily_send_message_pages(bundle)
    if not pages:
        return 0
    has_mms = bool(str(bundle.get("MMS문구", "") or "").strip())
    rcs_count = sum(bool(str(bundle.get(f"RCS문구{i}", "") or "").strip()) for i in range(1, 4))
    if has_mms and rcs_count and image_count == rcs_count:
        # MMS+RCS 문구 4개지만 이미지가 RCS 3장뿐이면 첫 이미지부터 RCS 1~3 매칭.
        # MMS 원문은 별도의 문구 화살표에서 볼 수 있습니다.
        return min(max(0, int(image_index) + 1), len(pages) - 1)
    return min(max(0, int(image_index)), len(pages) - 1)


def render_daily_send_message_html(
    bundle: dict,
    image_index: int = 0,
    image_count: int = 0,
    message_index: int | None = None,
) -> str:
    """현재 선택된 이미지/문구 페이지에 해당하는 MMS 또는 RCS 문구 하나만 표시합니다."""
    pages = daily_send_message_pages(bundle)
    if not pages:
        note = str(bundle.get("_diagnostic", "") or "문구가 연결되지 않았습니다.")
        return f'<div style="color:#6b7280">{_html.escape(note)}</div>'

    # 이미지와 문구 수가 같으면 이미지 화살표에 바로 따라갑니다.
    # 다를 때는 별도 문구 화살표로 누락 없이 모든 페이지를 볼 수 있게 합니다.
    selected = image_index if message_index is None else message_index
    selected = max(0, min(int(selected), len(pages) - 1))
    title, message = pages[selected]
    safe_title = _html.escape(title)
    safe_message = _html.escape(message).replace("\n", "<br>")
    body = (
        '<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px">'
        f'<div style="font-size:13px;font-weight:800;color:#2859bb">{safe_title}</div>'
        f'<div style="color:#64748b;font-size:12px;white-space:nowrap">{selected + 1} / {len(pages)}</div>'
        '</div>'
        f'<div style="white-space:normal;line-height:1.75;overflow-wrap:anywhere">{safe_message}</div>'
    )
    if bundle.get("_diagnostic"):
        body += (
            '<div style="font-size:11px;color:#9a6700;margin-top:10px">'
            + _html.escape(str(bundle["_diagnostic"])) + '</div>'
        )
    return body


def format_discount_percent(x):
    if pd.isna(x) or str(x).strip() in ["", "nan", "None"]:
        return ""
    try:
        value = float(str(x).replace("%", "").replace(",", "").strip())
        if abs(value) <= 1:
            value *= 100
        return f"{value:.0f}%"
    except (TypeError, ValueError):
        return str(x)


def format_integer_price(x):
    if pd.isna(x) or str(x).strip() in ["", "nan", "None"]:
        return ""
    try:
        return f"{float(str(x).replace(',', '')):,.0f}"
    except (TypeError, ValueError):
        return str(x)


def floor_discount_rate(normal_price, sale_price):
    """엑셀 =ROUNDDOWN(1-행사가/정상가, 2)와 동일하게 계산합니다."""
    try:
        normal = float(str(normal_price).replace(",", "").strip())
        sale = float(str(sale_price).replace(",", "").strip())
        if normal <= 0:
            return pd.NA
        return math.floor((1 - sale / normal) * 100) / 100
    except (TypeError, ValueError):
        return pd.NA


def parse_target_text(target_text: str) -> dict:
    text_value = str(target_text).replace(" ", "")
    gender = "여성" if "여성" in text_value else ("남성" if "남성" in text_value else "")
    age = "5060" if "5060" in text_value else ("3040" if "3040" in text_value else "")
    seg_match = re.search(r"SEG\s*([123])", text_value, flags=re.I)
    seg = seg_match.group(1) if seg_match else ""
    return {"성별": gender, "연령": age, "SEG": seg}


def _normalize_schedule_rule_text(value) -> str:
    """키워드 비교용 문자열: 소문자 + 모든 공백 제거."""
    return re.sub(r"\s+", "", str(value or "").strip().lower())


def _explicit_product_gender(product_name: str) -> str:
    """상품명에 성별이 명확히 적힌 경우 남성/여성을 우선 판정합니다.

    예: '여성용 면도기'는 일반 '면도기→여성 제외' 규칙보다 여성 명시를 우선합니다.
    남성·여성이 동시에 적힌 공용/혼합 상품은 명확한 단일 성별로 보지 않습니다.
    """
    name = _normalize_schedule_rule_text(product_name)
    female_markers = ["여성용", "여자용", "여성전용", "여성", "여자"]
    male_markers = ["남성용", "남자용", "남성전용", "남성", "남자"]
    has_female = any(marker in name for marker in female_markers)
    has_male = any(marker in name for marker in male_markers)
    if has_female and not has_male:
        return "여성"
    if has_male and not has_female:
        return "남성"
    return ""


def _default_schedule_exclusion_rules() -> pd.DataFrame:
    """편성제외규칙 탭이 없을 때 기존 성별 제외 동작을 유지하기 위한 기본 규칙."""
    rows = []
    for keyword in [
        "면도기", "전기면도기", "남성그루밍", "그루밍풀세트", "코털제거기",
        "남성드로즈", "남성언더웨어", "남성용", "남자용", "남성팬티",
    ]:
        rows.append({"구분": "키워드", "조건값": keyword, "제외타겟": "여성", "비고": "기존 기본 규칙"})
    for keyword in [
        "여성언더웨어", "여성용", "여자용", "여성팬티", "여성브라", "브라팬티",
    ]:
        rows.append({"구분": "키워드", "조건값": keyword, "제외타겟": "남성", "비고": "기존 기본 규칙"})
    return pd.DataFrame(rows)


def is_candidate_gender_compatible(
    candidate: pd.Series,
    target_text: str,
    exclusion_rules: pd.DataFrame | None = None,
) -> bool:
    """'편성제외규칙' 탭을 기준으로 상품의 타겟 편성 가능 여부를 판단합니다.

    우선순위
    1) 상품번호 직접 규칙(쇼라코드/알파코드)
    2) 상품명에 명확히 적힌 성별(여성/남성)
    3) 키워드 규칙: 여러 개가 걸리면 가장 구체적인(공백 제거 후 가장 긴) 조건 우선
    """
    target = parse_target_text(target_text)
    target_gender = target.get("성별", "")
    if target_gender not in ["남성", "여성"]:
        return True

    rules = exclusion_rules
    if rules is None or not isinstance(rules, pd.DataFrame) or rules.empty:
        rules = _default_schedule_exclusion_rules()
    else:
        rules = normalize_schedule_exclusion_rules(rules)

    # 1) 상품번호 직접 지정이 있으면 가장 먼저 적용합니다. 조건값은 쇼라/알파코드 모두 비교합니다.
    code_values = {
        clean_identifier_value(candidate.get("쇼라코드", "")),
        clean_identifier_value(candidate.get("알파코드", "")),
    }
    code_values.discard("")
    if code_values and not rules.empty:
        number_rules = rules[rules["구분"].eq("상품번호")].copy()
        if not number_rules.empty:
            direct = number_rules[number_rules["조건값"].map(clean_identifier_value).isin(code_values)]
            if not direct.empty:
                excluded = set(direct["제외타겟"].astype(str))
                return not ("전체" in excluded or target_gender in excluded)

    product_name = str(candidate.get("상품명", "")).strip()
    normalized_name = _normalize_schedule_rule_text(product_name)

    # 2) 상품명에 '여성/남성'이 명확히 있으면 일반 카테고리 키워드보다 우선합니다.
    explicit_gender = _explicit_product_gender(product_name)
    if explicit_gender:
        return target_gender == explicit_gender

    # 3) 일반 키워드 규칙. 공백 차이는 무시하고, 동시에 여러 규칙이 걸리면 더 긴 조건을 우선합니다.
    keyword_rules = rules[rules["구분"].eq("키워드")].copy()
    if keyword_rules.empty or not normalized_name:
        return True

    keyword_rules["_normalized_condition"] = keyword_rules["조건값"].map(_normalize_schedule_rule_text)
    keyword_rules = keyword_rules[keyword_rules["_normalized_condition"].ne("")].copy()
    matched = keyword_rules[
        keyword_rules["_normalized_condition"].map(lambda condition: condition in normalized_name)
    ].copy()
    if matched.empty:
        return True

    matched["_specificity"] = matched["_normalized_condition"].str.len()
    max_specificity = matched["_specificity"].max()
    most_specific = matched[matched["_specificity"].eq(max_specificity)]
    excluded = set(most_specific["제외타겟"].astype(str))
    return not ("전체" in excluded or target_gender in excluded)


def _build_schedule_history_index(history: pd.DataFrame) -> dict:
    """편성용 과거이력을 쇼라코드·알파코드·상품명별로 한 번만 인덱싱합니다.

    대량 주력상품 입력 시 상품마다 전체 history를 다시 순회하지 않도록
    값별 행 위치를 미리 저장해 이후 조회를 O(1)에 가깝게 처리합니다.
    """
    index = {"쇼라코드": {}, "알파코드": {}, "상품명": {}}
    if history is None or history.empty:
        return index

    def _append_positions(bucket: dict, values: pd.Series):
        for pos, value in enumerate(values.tolist()):
            if value:
                bucket.setdefault(value, []).append(pos)

    for key in ["쇼라코드", "알파코드"]:
        if key in history.columns:
            normalized = history[key].map(clean_identifier_value)
            _append_positions(index[key], normalized)

    if "상품명" in history.columns:
        normalized_names = history["상품명"].fillna("").astype(str).str.strip()
        _append_positions(index["상품명"], normalized_names)

    return index


def match_candidate_history(
    candidate: pd.Series,
    history: pd.DataFrame,
    history_index: dict | None = None,
) -> pd.DataFrame:
    """쇼라코드 → 알파코드 → 상품명 순으로 과거 이력을 찾습니다.

    history_index가 전달되면 전체 이력을 매번 필터링하지 않고 미리 만든
    위치 인덱스를 이용합니다. 기존 호출 호환성을 위해 인덱스가 없으면
    기존 방식으로도 동작합니다.
    """
    if history is None or history.empty:
        return pd.DataFrame(columns=getattr(history, "columns", None))

    if history_index is not None:
        for key in ["쇼라코드", "알파코드"]:
            value = clean_identifier_value(candidate.get(key, ""))
            positions = history_index.get(key, {}).get(value, []) if value else []
            if positions:
                return history.iloc[positions].sort_values("_date")

        name = str(candidate.get("상품명", "")).strip()
        positions = history_index.get("상품명", {}).get(name, []) if name else []
        if positions:
            return history.iloc[positions].sort_values("_date")
        return history.iloc[0:0].copy()

    for key in ["쇼라코드", "알파코드"]:
        value = clean_identifier_value(candidate.get(key, ""))
        if value and key in history.columns:
            matched = history[history[key].map(clean_identifier_value).eq(value)]
            if not matched.empty:
                return matched.sort_values("_date")

    name = str(candidate.get("상품명", "")).strip()
    if name and "상품명" in history.columns:
        return history[history["상품명"].astype(str).str.strip().eq(name)].sort_values("_date")

    return history.iloc[0:0].copy()


def candidate_slot_metrics(
    candidate: pd.Series,
    target_text: str,
    history: pd.DataFrame,
    history_index: dict | None = None,
) -> dict:
    hist = match_candidate_history(candidate, history, history_index)
    target = parse_target_text(target_text)

    if hist.empty:
        return {
            "이력여부": "신규",
            "추천매출": 0.0,
            "동일타겟평균": 0.0,
            "성연령평균": 0.0,
            "전체평균": 0.0,
            "최고매출": 0.0,
            "최근발송일": None,
            "직전행사가": None,
            "가격증감": None,
            "가격증감률": None,
            "이력": hist,
            "근거": "과거 동일 상품 발송 이력이 없어 신규 TEST 상품으로 후순위 배치",
        }

    h = hist.copy()
    same_exact = h.copy()
    if target["성별"] and "성별" in h.columns:
        same_exact = same_exact[same_exact["성별"].astype(str).str.strip().eq(target["성별"])]
    if target["연령"] and "연령" in h.columns:
        same_exact = same_exact[same_exact["연령"].map(clean_identifier_value).eq(target["연령"])]
    if target["SEG"] and "SEG" in h.columns:
        same_exact = same_exact[same_exact["SEG"].map(clean_identifier_value).eq(target["SEG"])]

    same_demo = h.copy()
    if target["성별"] and "성별" in h.columns:
        same_demo = same_demo[same_demo["성별"].astype(str).str.strip().eq(target["성별"])]
    if target["연령"] and "연령" in h.columns:
        same_demo = same_demo[same_demo["연령"].map(clean_identifier_value).eq(target["연령"])]

    exact_avg = float(same_exact["주문금액"].mean()) if not same_exact.empty else 0.0
    demo_avg = float(same_demo["주문금액"].mean()) if not same_demo.empty else 0.0
    overall_avg = float(h["주문금액"].mean()) if not h.empty else 0.0

    # 매출 우선: 동일 타겟 평균을 가장 강하게, 없으면 성별·연령, 전체 평균 순으로 사용
    if exact_avg > 0:
        expected = exact_avg
        base_reason = f"동일 타겟 과거 평균매출 {compact_money(exact_avg)}"
    elif demo_avg > 0:
        expected = demo_avg * 0.95
        base_reason = f"동일 성별·연령 과거 평균매출 {compact_money(demo_avg)}"
    else:
        expected = overall_avg * 0.85
        base_reason = f"전체 과거 평균매출 {compact_money(overall_avg)}"

    latest = h.sort_values("_date").iloc[-1]
    previous_price = float(latest.get("멤버십혜택가", 0)) if pd.notna(latest.get("멤버십혜택가", pd.NA)) else 0
    current_price = float(candidate.get("행사가", 0))
    price_change = current_price - previous_price if previous_price > 0 else None
    price_rate = price_change / previous_price if previous_price > 0 else None

    # 가격은 매출 다음의 보조 기준으로만 약하게 반영
    if price_rate is not None:
        if price_rate <= -0.05:
            expected *= 1.05
        elif price_rate >= 0.10:
            expected *= 0.90
        elif price_rate >= 0.05:
            expected *= 0.95

    best_row = h.loc[h["주문금액"].idxmax()]
    best_target = target_label(best_row)

    price_reason = ""
    if price_change is not None:
        if price_change > 0:
            price_reason = f"직전 대비 {format_integer_price(price_change)}원 인상"
        elif price_change < 0:
            price_reason = f"직전 대비 {format_integer_price(abs(price_change))}원 인하"
        else:
            price_reason = "직전 발송가와 동일"

    return {
        "이력여부": "이력 있음",
        "추천매출": expected,
        "동일타겟평균": exact_avg,
        "성연령평균": demo_avg,
        "전체평균": overall_avg,
        "최고매출": float(h["주문금액"].max()),
        "최고타겟": best_target,
        "최근발송일": latest["_date"],
        "직전행사가": previous_price,
        "가격증감": price_change,
        "가격증감률": price_rate,
        "이력": h,
        "근거": " · ".join(x for x in [base_reason, price_reason] if x),
    }


def build_schedule_recommendations(
    slots: pd.DataFrame,
    candidates: pd.DataFrame,
    history: pd.DataFrame,
    cooldown_days: int,
    max_weekly_count: int,
    exclusion_rules: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, dict]:
    """입력 후보 안에서 매출 우선으로 배치하며 재편성 제한일은 슬롯별 발송일 기준으로 판단합니다."""
    result_rows = []
    detail_map = {}
    weekly_counts = {}
    day_products = {}

    # 대량 후보에서도 과거이력 전체를 후보마다 다시 훑지 않도록 한 번만 인덱싱합니다.
    history_index = _build_schedule_history_index(history)

    for slot_idx, slot in slots.iterrows():
        target = str(slot.get("타겟", "")).strip()
        product_count = int(float(slot.get("상품수", 0) or 0))
        if not target or product_count <= 0:
            continue

        slot_date = pd.to_datetime(slot.get("발송일"), errors="coerce")
        day_key = slot_date.strftime("%Y-%m-%d") if pd.notna(slot_date) else f"slot-{slot_idx}"
        day_products.setdefault(day_key, set())

        # 같은 슬롯 안에서는 동일 상품이 여러 행으로 입력되어도 1개 후보로만 사용합니다.
        # 상품 식별 우선순위: 쇼라코드 → 알파코드 → 상품명
        ranked_by_product = {}
        for cand_idx, candidate in candidates.iterrows():
            # 성별 전용 상품은 타겟 부적합 시 점수 계산 전에 후보군에서 제외합니다.
            if not is_candidate_gender_compatible(candidate, target, exclusion_rules):
                continue

            product_key = (
                clean_identifier_value(candidate.get("쇼라코드", ""))
                or clean_identifier_value(candidate.get("알파코드", ""))
                or str(candidate.get("상품명", "")).strip()
            )
            if not product_key:
                continue
            if product_key in day_products[day_key]:
                continue
            if weekly_counts.get(product_key, 0) >= max_weekly_count:
                continue

            metrics = candidate_slot_metrics(candidate, target, history, history_index)
            latest_date = metrics.get("최근발송일")
            # 재편성 제한일은 전체 편성안의 최초 날짜가 아니라
            # 현재 처리 중인 슬롯의 실제 발송일을 기준으로 개별 판단합니다.
            if latest_date is not None and pd.notna(latest_date) and pd.notna(slot_date):
                elapsed = (
                    pd.Timestamp(slot_date).normalize()
                    - pd.Timestamp(latest_date).normalize()
                ).days
                if elapsed < cooldown_days:
                    continue

            candidate_rank = (
                float(metrics.get("추천매출", 0) or 0),
                float(candidate.get("할인율계산값", 0) or 0),
            )
            previous = ranked_by_product.get(product_key)
            if previous is None or candidate_rank > previous[0]:
                ranked_by_product[product_key] = (
                    candidate_rank,
                    cand_idx,
                    product_key,
                    metrics,
                )

        ranked = [
            (rank_key[0], cand_idx, product_key, metrics)
            for rank_key, cand_idx, product_key, metrics in ranked_by_product.values()
        ]
        ranked.sort(
            key=lambda x: (
                x[0],
                float(candidates.loc[x[1], "할인율계산값"] or 0),
            ),
            reverse=True,
        )
        selected = ranked[:product_count]

        for order_no, (_, cand_idx, product_key, metrics) in enumerate(selected, start=1):
            candidate = candidates.loc[cand_idx]
            row = {
                "발송일": slot_date.strftime("%Y-%m-%d") if pd.notna(slot_date) else "",
                "시간대": str(slot.get("시간대", "")).strip(),
                "타겟": target,
                "전시순서": order_no,
                "알파코드": clean_identifier_value(candidate.get("알파코드", "")),
                "쇼라코드": clean_identifier_value(candidate.get("쇼라코드", "")),
                "상품명": str(candidate.get("상품명", "")).strip(),
                "정상가": float(candidate.get("정상가", 0)),
                "행사가": float(candidate.get("행사가", 0)),
                "할인율": candidate.get("할인율", ""),
                "예상매출": metrics["추천매출"],
            }
            result_rows.append(row)
            detail_map[(row["발송일"], row["시간대"], target, row["알파코드"], row["쇼라코드"], row["상품명"])] = metrics
            weekly_counts[product_key] = weekly_counts.get(product_key, 0) + 1
            day_products[day_key].add(product_key)

    return pd.DataFrame(result_rows), detail_map


def schedule_history_table(hist: pd.DataFrame, current_price: float) -> pd.DataFrame:
    if hist.empty:
        return pd.DataFrame(columns=[
            "발송일", "타겟", "소재", "멤버십혜택가", "현재가 대비", "주문금액", "프로모션"
        ])

    view = hist.sort_values("_date", ascending=False).copy()
    view["_date"] = pd.to_datetime(view.get("_date"), errors="coerce")
    view["발송일"] = view["_date"].dt.strftime("%Y-%m-%d").fillna("-")
    view["타겟"] = view.apply(target_label, axis=1)

    promotions = st.session_state.get(
        "promotions",
        pd.DataFrame(columns=["프로모션명", "_start_date", "_end_date", "스킴"]),
    )
    view["프로모션"] = view["_date"].map(
        lambda value: promotion_name_for_date(value, promotions)
    )

    view["현재가 대비"] = current_price - view["멤버십혜택가"]
    cols = ["발송일", "타겟", "소재", "멤버십혜택가", "현재가 대비", "주문금액", "프로모션"]
    return view[[c for c in cols if c in view.columns]].head(20)


def schedule_target_summary(hist: pd.DataFrame) -> pd.DataFrame:
    if hist.empty:
        return pd.DataFrame(columns=[
            "타겟", "운영횟수", "평균매출", "최고매출", "최근발송일", "프로모션"
        ])

    h = hist.copy()
    h["타겟"] = h.apply(target_label, axis=1)
    h["_date"] = pd.to_datetime(h.get("_date"), errors="coerce")

    summary = h.groupby("타겟", as_index=False).agg(
        운영횟수=("상품명", "size"),
        평균매출=("주문금액", "mean"),
        최고매출=("주문금액", "max"),
        최근발송일=("_date", "max"),
    ).sort_values(["평균매출", "최고매출"], ascending=False)

    promotions = st.session_state.get(
        "promotions",
        pd.DataFrame(columns=["프로모션명", "_start_date", "_end_date", "스킴"]),
    )
    summary["프로모션"] = summary["최근발송일"].map(
        lambda value: promotion_name_for_date(value, promotions)
    )
    summary["최근발송일"] = summary["최근발송일"].dt.strftime("%Y-%m-%d").fillna("-")

    return summary[[
        "타겟", "운영횟수", "평균매출", "최고매출", "최근발송일", "프로모션"
    ]]



def apply_home_analysis_date_filter(
    df: pd.DataFrame,
    mode: str,
    base_start,
    base_end,
    include_ranges: list,
    exclude_ranges: list,
) -> pd.DataFrame:
    """Home 메뉴 전용 분석 기간 필터. 원본 DataFrame은 변경하지 않는다."""
    if df is None or df.empty or "_date" not in df.columns:
        return df.copy() if isinstance(df, pd.DataFrame) else pd.DataFrame()

    result = df.copy()
    normalized_dates = pd.to_datetime(result["_date"], errors="coerce").dt.normalize()
    base_start_ts = pd.to_datetime(base_start, errors="coerce")
    base_end_ts = pd.to_datetime(base_end, errors="coerce")

    if pd.isna(base_start_ts) or pd.isna(base_end_ts) or base_start_ts > base_end_ts:
        return result.iloc[0:0].copy()

    base_start_ts = base_start_ts.normalize()
    base_end_ts = base_end_ts.normalize()
    mask = normalized_dates.between(base_start_ts, base_end_ts, inclusive="both")
    result = result.loc[mask].copy()

    def _range_mask(date_series: pd.Series, ranges: list) -> pd.Series:
        combined = pd.Series(False, index=date_series.index, dtype=bool)
        for item in ranges or []:
            start_value = item.get("start") if isinstance(item, dict) else None
            end_value = item.get("end") if isinstance(item, dict) else None
            start_ts = pd.to_datetime(start_value, errors="coerce")
            end_ts = pd.to_datetime(end_value, errors="coerce")
            if pd.isna(start_ts) or pd.isna(end_ts) or start_ts > end_ts:
                continue
            combined |= date_series.between(
                start_ts.normalize(), end_ts.normalize(), inclusive="both"
            )
        return combined

    result_dates = pd.to_datetime(result["_date"], errors="coerce").dt.normalize()
    if mode in {"포함구간", "포함 + 제외"}:
        result = result.loc[_range_mask(result_dates, include_ranges)].copy()
        result_dates = pd.to_datetime(result["_date"], errors="coerce").dt.normalize()

    if mode in {"제외구간", "포함 + 제외"} and not result.empty:
        result = result.loc[~_range_mask(result_dates, exclude_ranges)].copy()

    return result.sort_values("_date", kind="stable").copy()


def apply_home_send_type_filter(df: pd.DataFrame, send_type: str) -> pd.DataFrame:
    """Home 분석용 발송 유형 필터. 구분값이 없는 기존 데이터는 MMS로 본다."""
    if df is None or not isinstance(df, pd.DataFrame) or df.empty:
        return df.copy() if isinstance(df, pd.DataFrame) else pd.DataFrame()

    selected_type = str(send_type or "전체").strip().upper()
    if selected_type not in {"MMS", "RCS"}:
        return df.copy()

    d = df.copy()

    def _normalize_send_type(value) -> str:
        raw = str(value or "").strip()
        upper = raw.upper()
        if "RCS" in upper or "CAROUSEL" in upper or "캐러셀" in raw:
            return "RCS"
        if "MMS" in upper or "멀티미디어" in raw:
            return "MMS"
        return ""

    channel_col = first_col(d, [
        "발송방식", "발송 방식", "발송채널", "발송 채널", "채널",
        "발송유형", "발송 유형", "메시지유형", "메시지 유형",
        "메시지타입", "메시지 타입", "발송타입", "발송 타입",
    ])
    if channel_col:
        channel = d[channel_col].map(_normalize_send_type)
    else:
        channel = pd.Series("", index=d.index, dtype="object")

    text_cols = [
        col for col in ["캠페인명", "캠페인", "소재", "소재명", "메시지명", "발송명"]
        if col in d.columns
    ]
    if text_cols:
        combined_text = d[text_cols].fillna("").astype(str).agg(" ".join, axis=1)
        fallback = combined_text.map(_normalize_send_type)
        blank_mask = channel.eq("")
        channel.loc[blank_mask] = fallback.loc[blank_mask]

    channel.loc[channel.eq("")] = "MMS"
    return d.loc[channel.eq(selected_type)].sort_values("_date", kind="stable").copy()


def _home_analysis_valid_range_count(ranges: list) -> tuple[int, int]:
    valid_count = 0
    invalid_count = 0
    for item in ranges or []:
        start_ts = pd.to_datetime(item.get("start"), errors="coerce")
        end_ts = pd.to_datetime(item.get("end"), errors="coerce")
        if pd.isna(start_ts) or pd.isna(end_ts) or start_ts > end_ts:
            invalid_count += 1
        else:
            valid_count += 1
    return valid_count, invalid_count


def _home_analysis_range_summary(ranges: list, include_reason: bool = False) -> str:
    """접힌 구간 제목에 표시할 간단 요약을 반환한다."""
    valid_items = []
    for item in ranges or []:
        start_ts = pd.to_datetime(item.get("start"), errors="coerce")
        end_ts = pd.to_datetime(item.get("end"), errors="coerce")
        if pd.isna(start_ts) or pd.isna(end_ts) or start_ts > end_ts:
            continue
        valid_items.append((item, start_ts.normalize(), end_ts.normalize()))

    if not valid_items:
        return "유효 구간 없음"

    first_item, first_start, first_end = valid_items[0]
    summary = f"{first_start:%Y-%m-%d}~{first_end:%m-%d}"
    if include_reason:
        reason = str(first_item.get("reason", "") or "").strip()
        if reason:
            summary += f" · {reason}"
    if len(valid_items) > 1:
        summary += f" 외 {len(valid_items) - 1}건"
    return summary


def _home_analysis_default_state(home_data_min, home_data_max) -> tuple[dict, dict]:
    """Home 분석 조건의 Draft/Applied 기본 상태를 생성한다."""
    draft = {
        "mode": "전체",
        "send_type": "전체",
        "base_start": home_data_min,
        "base_end": home_data_max,
        "include_ranges": [{"id": 1, "start": home_data_min, "end": home_data_max}],
        "exclude_ranges": [{
            "id": 1,
            "start": home_data_min,
            "end": home_data_min,
            "reason_type": "사유 없음",
            "reason_detail": "",
            "reason": "",
        }],
        "next_include_id": 2,
        "next_exclude_id": 2,
    }
    applied = {
        "mode": "전체",
        "send_type": "전체",
        "base_start": home_data_min,
        "base_end": home_data_max,
        "include_ranges": [dict(x) for x in draft["include_ranges"]],
        "exclude_ranges": [dict(x) for x in draft["exclude_ranges"]],
    }
    return draft, applied


@st.cache_data(show_spinner=False)
def _build_product_group_summary_cached(
    _products: pd.DataFrame,
    start_date,
    end_date,
    data_version: str,
) -> pd.DataFrame:
    """상품구분 요약을 데이터 버전·조회 기간별로 캐시한다.

    `_products`는 선행 밑줄 인수로 두어 대용량 DataFrame 해시 비용을 피하고,
    실제 캐시 무효화는 `data_version`으로 제어한다.
    """
    _ = data_version  # Streamlit 캐시 키에만 사용

    if _products is None or _products.empty:
        return pd.DataFrame()

    work = _products
    date_values = pd.to_datetime(work.get("_date"), errors="coerce")
    start_ts = pd.Timestamp(start_date).normalize()
    end_ts = pd.Timestamp(end_date).normalize()
    filt = work[date_values.between(start_ts, end_ts, inclusive="both")].copy()

    product_code_keys = [c for c in ["쇼라코드", "알파코드"] if c in filt.columns]
    group_keys = product_code_keys if product_code_keys else ["상품명"]

    if filt.empty:
        empty_cols = group_keys + [
            "상품명", "상품명검색", "운영횟수", "최고실적",
            "최저실적", "평균실적", "최근실적", "평균 대비", "등급",
        ]
        return pd.DataFrame(columns=list(dict.fromkeys(empty_cols)))

    grouped = filt.groupby(group_keys, dropna=False, as_index=False).agg(
        운영횟수=("상품명", "size"),
        최고실적=("주문금액", "max"),
        최저실적=("주문금액", "min"),
        평균실적=("주문금액", "mean"),
    )

    # 조회 기간 내 가장 최근 발송 1건의 주문금액을 최근실적으로 사용
    # 동일 날짜가 여러 건이면 원본 데이터에서 더 뒤에 있는 행을 최근 건으로 간주
    latest_perf_source = filt[group_keys + ["_date", "주문금액"]].copy()
    latest_perf_source["__row_order"] = range(len(latest_perf_source))
    latest_perf_source["_date"] = pd.to_datetime(latest_perf_source["_date"], errors="coerce")
    latest_perf = (
        latest_perf_source
        .sort_values(["_date", "__row_order"], kind="stable", na_position="first")
        .drop_duplicates(group_keys, keep="last")
        [group_keys + ["주문금액"]]
        .rename(columns={"주문금액": "최근실적"})
    )
    grouped = grouped.merge(latest_perf, on=group_keys, how="left")
    avg_perf = pd.to_numeric(grouped["평균실적"], errors="coerce")
    recent_perf = pd.to_numeric(grouped["최근실적"], errors="coerce")
    grouped["평균 대비"] = ((recent_perf / avg_perf) - 1) * 100
    grouped.loc[avg_perf.eq(0) | avg_perf.isna(), "평균 대비"] = pd.NA

    if product_code_keys and "상품명" in filt.columns:
        # 화면에는 동일 상품번호의 가장 최근 상품명을 대표 상품명으로 표시
        name_source = filt[group_keys + ["상품명", "_date"]].copy()
        name_source["상품명"] = name_source["상품명"].fillna("").astype(str).str.strip()
        valid_name_source = name_source[name_source["상품명"].ne("")].copy()

        if not valid_name_source.empty:
            latest_names = (
                valid_name_source
                .sort_values("_date")
                .drop_duplicates(group_keys, keep="last")
                [group_keys + ["상품명"]]
            )
            name_history = (
                valid_name_source
                .groupby(group_keys, dropna=False)["상품명"]
                .agg(lambda values: " | ".join(dict.fromkeys(values.tolist())))
                .reset_index(name="상품명검색")
            )
            grouped = grouped.merge(latest_names, on=group_keys, how="left")
            grouped = grouped.merge(name_history, on=group_keys, how="left")
        else:
            grouped["상품명"] = ""
            grouped["상품명검색"] = ""
    else:
        grouped["상품명검색"] = grouped.get("상품명", "").astype(str)

    grouped["상품명"] = grouped["상품명"].fillna("")
    grouped["상품명검색"] = grouped["상품명검색"].fillna(grouped["상품명"]).astype(str)
    grouped["등급"] = grouped["평균실적"].apply(product_grade)
    return grouped



# ─────────────────────────────────────────────────────────────────────────────
# V1.5 전체 메뉴 공통 계산 캐시
# - Streamlit rerun 시 동일 데이터·동일 조건의 대용량 집계/인사이트를 재사용
# - 데이터가 새로 동기화되면 data_version 변경을 기준으로 자동 초기화
# ─────────────────────────────────────────────────────────────────────────────
def _menu_cache_get(namespace: str, key, builder, max_entries: int = 12):
    """세션 내 메뉴별 계산 결과를 데이터 버전·조건별로 재사용한다."""
    data_version = str(
        st.session_state.get("data_version")
        or f"session:{id(st.session_state.get('products'))}:{id(st.session_state.get('sends'))}"
    )
    root = st.session_state.setdefault("_menu_compute_cache_v1_5", {})
    if root.get("_data_version") != data_version:
        root.clear()
        root["_data_version"] = data_version

    bucket = root.setdefault(namespace, {})
    cache_key = repr(key)
    if cache_key not in bucket:
        bucket[cache_key] = builder()
        while len(bucket) > max_entries:
            oldest_key = next(iter(bucket))
            bucket.pop(oldest_key, None)
    return bucket[cache_key]


def _range_signature(ranges: list, include_reason: bool = False) -> tuple:
    values = []
    for item in ranges or []:
        start = pd.to_datetime(item.get("start"), errors="coerce")
        end = pd.to_datetime(item.get("end"), errors="coerce")
        reason = str(item.get("reason", "") or "").strip() if include_reason else ""
        values.append((
            start.strftime("%Y-%m-%d") if pd.notna(start) else "",
            end.strftime("%Y-%m-%d") if pd.notna(end) else "",
            reason,
        ))
    return tuple(values)


def _small_dataframe_signature(df: pd.DataFrame, columns: list[str] | None = None) -> str:
    if df is None or df.empty:
        return "empty"
    use_cols = [c for c in (columns or list(df.columns)) if c in df.columns]
    safe = df[use_cols].copy() if use_cols else df.copy()
    safe = safe.fillna("").astype(str)
    hashed = pd.util.hash_pandas_object(safe, index=True).values.tobytes()
    return hashlib.sha256(hashed).hexdigest()


def _build_home_aggregate_bundle(
    sends: pd.DataFrame,
    products: pd.DataFrame,
    mode: str,
    send_type: str,
    base_start,
    base_end,
    include_ranges: list,
    exclude_ranges: list,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    filtered = apply_home_analysis_date_filter(
        sends, mode, base_start, base_end, include_ranges, exclude_ranges
    )
    filtered = apply_home_send_type_filter(filtered, send_type)
    return (
        aggregate_send(filtered, "Monthly", products),
        aggregate_send(filtered, "Weekly", products),
    )


def _build_daily_menu_bundle(
    products: pd.DataFrame,
    sends: pd.DataFrame,
    lowest: pd.DataFrame,
    selected_date,
) -> dict:
    """일일실적의 상품 연결·최고이력·인사이트를 선택일 기준 한 번만 계산한다."""
    selected_ts = pd.Timestamp(selected_date).normalize()
    product_dates = pd.to_datetime(products.get("_date"), errors="coerce").dt.normalize()
    send_dates = pd.to_datetime(sends.get("_date"), errors="coerce").dt.normalize()
    pday = products.loc[product_dates.eq(selected_ts)].copy()
    sday = sends.loc[send_dates.eq(selected_ts)].copy()
    pday = merge_lowest_price(pday, lowest)

    if not sday.empty:
        # 소재 시트 시간대가 '1000'·'10시' 형식이어도
        # 10:00 → 12:00 → 16:00의 실제 시간 오름차순으로 고정합니다.
        sday["_sort_time_key"] = sday.apply(_daily_row_time, axis=1)
        sday["_sort_time_minutes"] = sday["_sort_time_key"].map(_daily_time_minutes)
        sort_cols = ["_sort_time_minutes"]
        for _tie_col in ["소재"]:
            if _tie_col in sday.columns:
                sort_cols.append(_tie_col)
        sday = sday.sort_values(sort_cols, kind="stable", na_position="last")

    # 소재 시트의 실제 발송시간·소재가 같은 타겟 분할행은 하나의 소재 화면으로 묶습니다.
    grouped_sends = []
    group_positions = {}
    for _, raw_send_row in sday.iterrows():
        time_value = _daily_row_time(raw_send_row)
        material = str(raw_send_row.get("소재", "") or "").strip()
        if material.lower() in {"nan", "nat", "none"}:
            material = ""
        group_key = (time_value, material)
        if group_key not in group_positions:
            group_positions[group_key] = len(grouped_sends)
            grouped_sends.append({
                "time_value": time_value,
                "material": material,
                "send_rows": [],
            })
        group = grouped_sends[group_positions[group_key]]
        group["send_rows"].append(raw_send_row.to_dict())

    sections = []
    # 그룹화된 실제 소재 순서대로 01, 02, 03 ... 이미지 슬롯을 부여합니다.
    for asset_slot, group in enumerate(grouped_sends, start=1):
        time_value = group["time_value"]
        material = group["material"]
        send_rows = group["send_rows"]
        send_row = pd.Series(send_rows[0]) if send_rows else pd.Series(dtype="object")

        matched = pday.copy()

        # 상품 시트 발송일·시간대와 소재 시트 발송일·시간대를 정확히 연결합니다.
        if not matched.empty:
            if time_value:
                product_time_keys = matched.apply(_daily_row_time, axis=1)
                matched = matched[product_time_keys.eq(time_value)]
            else:
                matched = matched.iloc[0:0].copy()

        if "소재" in matched.columns and material:
            material_match = matched[
                matched["소재"].fillna("").astype(str).str.strip().eq(material)
            ]
            if not material_match.empty:
                matched = material_match

        if not matched.empty and not time_value and "시간대" in matched.columns:
            matched_times = [
                key for key in matched["시간대"].map(_v4482_time_key).tolist() if key
            ]
            if matched_times:
                time_value = matched_times[0]

        reports = []
        if not matched.empty:
            matched = matched.copy()
            matched["상품등급"] = matched["주문금액"].map(product_grade)
            matched = add_history_columns(matched, products)
            sort_cols = [c for c in ["전시순서", "상품명"] if c in matched.columns]
            if sort_cols:
                matched = matched.sort_values(sort_cols)

            for _, product_row in matched.iterrows():
                saved_issue = get_effective_issue(product_row)
                report = generate_insight_report(product_row, products, saved_issue)
                reports.append({
                    "row": product_row.to_dict(),
                    "issue": saved_issue,
                    "report": report,
                })

        sections.append({
            "send_row": send_row.to_dict(),
            "send_rows": send_rows,
            "time_value": time_value,
            "material": material,
            "asset_slot": asset_slot,
            "matched": matched,
            "reports": reports,
        })

    return {"pday": pday, "sday": sday, "sections": sections}


@st.cache_data(show_spinner=False)
def _encode_daily_image_cached(path_text: str, modified_ns: int) -> tuple[str, str]:
    """동일 이미지의 디스크 읽기·base64 인코딩을 반복하지 않는다."""
    import base64
    _ = modified_ns
    image_path = Path(path_text)
    mime_map = {
        ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".png": "image/png", ".webp": "image/webp",
    }
    mime = mime_map.get(image_path.suffix.lower(), "image/jpeg")
    encoded = base64.b64encode(image_path.read_bytes()).decode("utf-8")
    return mime, encoded




def _weekly_send_carousel_match_products(send_row: pd.Series, pw: pd.DataFrame) -> pd.DataFrame:
    """상품 시트와 소재 시트의 실제 발송일·시간대로 상품을 연결합니다."""
    if pw is None or pw.empty:
        return pd.DataFrame()

    matched = pw.copy()

    send_date = pd.to_datetime(send_row.get("_date"), errors="coerce")
    if pd.notna(send_date) and "_date" in matched.columns:
        product_dates = pd.to_datetime(matched["_date"], errors="coerce").dt.normalize()
        matched = matched[product_dates.eq(pd.Timestamp(send_date).normalize())]

    send_time = _daily_row_time(send_row)
    if send_time and "시간대" in matched.columns:
        matched = matched[matched["시간대"].map(_v4482_time_key).eq(send_time)]
    elif not send_time:
        matched = matched.iloc[0:0].copy()

    material = str(send_row.get("소재", "") or "").strip()
    if material and material.lower() not in {"nan", "none", "nat"} and "소재" in matched.columns:
        material_match = matched[
            matched["소재"].fillna("").astype(str).str.strip().eq(material)
        ]
        if not material_match.empty:
            matched = material_match

    sort_cols = [c for c in ["전시순서", "상품명"] if c in matched.columns]
    if sort_cols:
        matched = matched.sort_values(sort_cols, kind="stable", na_position="last")
    return matched.copy()


def _weekly_send_carousel_product_view(matched: pd.DataFrame) -> pd.DataFrame:
    """주간 MMS 발송 캐러셀 오른쪽 상품표를 요청 컬럼 순서로 구성합니다."""
    if matched is None or matched.empty:
        return pd.DataFrame(columns=[
            "전시순서", "MD", "상품명", "멤버십혜택가", "주문건수",
            "주문수량", "주문금액", "추가노출", "최저가 여부", "재편성",
        ])

    prepared = matched.copy()
    lowest_status = prepared.get("최저가 확보", pd.Series("", index=prepared.index)).fillna("").astype(str).str.strip()
    if lowest_status.eq("").all():
        if "최저가 여부" in prepared.columns:
            prepared["최저가 확보"] = prepared["최저가 여부"]
        elif "발송일 최저가" in prepared.columns and "멤버십혜택가" in prepared.columns:
            prepared = merge_lowest_price(prepared)

    columns = [
        "전시순서", "MD", "상품명", "멤버십혜택가", "주문건수",
        "주문수량", "주문금액", "추가노출", "최저가 확보", "재편성",
    ]
    view = prepared[[c for c in columns if c in prepared.columns]].copy()
    for c in columns:
        if c not in view.columns:
            view[c] = ""
    view = view[columns]
    view = view.rename(columns={"최저가 확보": "최저가 여부"})

    # 표 하단 합계행: 주문건수·주문수량·주문금액만 집계합니다.
    total_row = {c: "" for c in view.columns}
    total_row["전시순서"] = "합계"
    for c in ["주문건수", "주문수량", "주문금액"]:
        source = prepared[c] if c in prepared.columns else pd.Series(0, index=prepared.index)
        total_row[c] = pd.to_numeric(source, errors="coerce").fillna(0).sum()
    view = pd.concat([view, pd.DataFrame([total_row])], ignore_index=True)

    if "전시순서" in view.columns:
        order_raw = view["전시순서"].copy()
        order_num = pd.to_numeric(view["전시순서"], errors="coerce")
        view["전시순서"] = [
            f"{int(number)}" if pd.notna(number)
            else ("합계" if str(raw).strip() == "합계" else "")
            for raw, number in zip(order_raw, order_num)
        ]
    if "멤버십혜택가" in view.columns:
        view["멤버십혜택가"] = view["멤버십혜택가"].map(
            lambda v: format_integer_price(v) if str(v).strip() not in {"", "nan", "None"} else ""
        )
    for c in ["주문건수", "주문수량", "주문금액"]:
        if c in view.columns:
            view[c] = view[c].map(
                lambda v: format_integer_price(v) if str(v).strip() not in {"", "nan", "None"} else ""
            )
    for c in ["MD", "상품명", "추가노출", "재편성", "최저가 여부"]:
        if c in view.columns:
            view[c] = view[c].fillna("").astype(str).replace({"nan": "", "None": ""})
    return clean_identifier_columns(view)


@st.cache_data(show_spinner=False, ttl=30)
def _build_weekly_send_carousel_items(
    pw: pd.DataFrame,
    sw: pd.DataFrame,
    messages_df: pd.DataFrame | None = None,
) -> list[dict]:
    """일일실적과 같은 기준으로 주간 소재·문구·상품표 묶음을 만듭니다.

    같은 날짜·시간·소재를 타겟별(v1/v2 포함)로 나눠 발송한 행은 하나의
    소재 화면으로 묶습니다. 이미지 슬롯도 원본 행 수가 아니라 이 묶음의
    실제 시간순으로 01, 02, 03 ... 을 부여합니다.
    """
    if sw is None or sw.empty:
        return []

    send_rows = sw.copy()
    send_rows["_carousel_date"] = pd.to_datetime(send_rows.get("_date"), errors="coerce").dt.normalize()
    send_rows["_carousel_time_key"] = send_rows.apply(_daily_row_time, axis=1)
    send_rows["_carousel_time"] = pd.to_datetime(
        "2000-01-01 " + send_rows["_carousel_time_key"].replace("", pd.NA).astype("string"),
        errors="coerce",
    )
    sort_cols = ["_carousel_date", "_carousel_time"]
    for tie_col in ["소재"]:
        if tie_col in send_rows.columns:
            sort_cols.append(tie_col)
    send_rows = send_rows.sort_values(sort_cols, kind="stable", na_position="last").copy()

    # 일일실적과 동일하게 날짜·시간·소재가 같은 타겟 분할행을 한 묶음으로 만듭니다.
    grouped_sends = []
    group_positions = {}
    for _, raw_send_row in send_rows.iterrows():
        send_date = pd.to_datetime(raw_send_row.get("_carousel_date"), errors="coerce")
        date_key = send_date.strftime("%Y-%m-%d") if pd.notna(send_date) else ""
        time_value = str(raw_send_row.get("_carousel_time_key", "") or "").strip()
        material = str(raw_send_row.get("소재", "") or "").strip()
        if material.lower() in {"nan", "none", "nat"}:
            material = ""
        group_key = (date_key, time_value, material)
        if group_key not in group_positions:
            group_positions[group_key] = len(grouped_sends)
            grouped_sends.append({
                "date": send_date,
                "time_value": time_value,
                "material": material,
                "send_rows": [],
            })
        grouped_sends[group_positions[group_key]]["send_rows"].append(raw_send_row.to_dict())

    # 각 날짜 안에서 실제 소재 묶음 순서대로 이미지 슬롯을 부여합니다.
    daily_slots = {}
    for group in grouped_sends:
        group_date = group["date"]
        date_key = group_date.strftime("%Y-%m-%d") if pd.notna(group_date) else ""
        daily_slots[date_key] = daily_slots.get(date_key, 0) + 1
        group["asset_slot"] = daily_slots[date_key]

    items = []
    for group in grouped_sends:
        grouped_rows = group["send_rows"]
        send_row = pd.Series(grouped_rows[0]) if grouped_rows else pd.Series(dtype="object")
        matched = _weekly_send_carousel_match_products(send_row, pw)
        send_date = group["date"]
        slot = int(group.get("asset_slot", 1) or 1)
        time_value = group["time_value"]
        material = group["material"]

        asset_key = daily_asset_key(send_date, time_value, slot_index=slot)
        image_paths = find_daily_images(asset_key)
        message_text = extract_mms_message(matched, send_row, messages_df)
        product_view = _weekly_send_carousel_product_view(matched)

        target_labels = []
        for grouped_row in grouped_rows:
            target_parts = []
            for key in ["성별", "연령"]:
                value = clean_identifier_value(grouped_row.get(key, ""))
                if value:
                    target_parts.append(value)
            seg_value = clean_identifier_value(grouped_row.get("SEG", ""))
            if seg_value:
                target_parts.append(
                    f"SEG{seg_value}"
                    if not str(seg_value).upper().startswith("SEG")
                    else str(seg_value)
                )
            target_label_text = " ".join(target_parts)
            if target_label_text and target_label_text not in target_labels:
                target_labels.append(target_label_text)

        items.append({
            "send_row": send_row.to_dict(),
            "send_rows": grouped_rows,
            "date": send_date,
            "time": time_value,
            "material": material,
            "target": " / ".join(target_labels),
            "asset_key": asset_key,
            "image_paths": image_paths,
            "message_text": message_text,
            "product_view": product_view,
        })
    return items


_weekly_fragment = getattr(st, "fragment", lambda func: func)


@_weekly_fragment
def render_weekly_send_carousel(
    pw: pd.DataFrame,
    sw: pd.DataFrame,
    messages_df: pd.DataFrame | None,
    selected_year: int,
    week: str,
) -> None:
    """주간 상품/발송 그래프 아래에서 발송별 이미지·문구·상품표를 함께 넘겨봅니다."""
    items = _build_weekly_send_carousel_items(pw, sw, messages_df)
    st.markdown('<div class="subsection-title">MMS 발송 소재 · 문구</div>', unsafe_allow_html=True)
    if not items:
        st.info("선택 주차의 MMS 발송 소재가 없습니다.")
        return

    state_key = f"weekly_send_carousel_index_{selected_year}_{week}"
    current_index = int(st.session_state.get(state_key, 0) or 0)
    if current_index < 0 or current_index >= len(items):
        current_index = 0

    nav_prev, nav_center, nav_next = st.columns([0.75, 4.5, 0.75])
    if nav_prev.button("◀ 이전", key=f"{state_key}_prev", use_container_width=True):
        current_index = (current_index - 1) % len(items)
    if nav_next.button("다음 ▶", key=f"{state_key}_next", use_container_width=True):
        current_index = (current_index + 1) % len(items)
    st.session_state[state_key] = current_index

    item = items[current_index]
    date_text = item["date"].strftime("%Y-%m-%d") if pd.notna(item["date"]) else "-"
    meta_parts = [date_text, item["time"] or "-", item["material"] or "소재명 없음"]
    if item["target"]:
        meta_parts.append(item["target"])
    nav_center.markdown(
        "<div style='text-align:center; padding-top:0.5rem; font-weight:800;'>"
        f"{current_index + 1} / {len(items)} &nbsp;·&nbsp; {_html.escape(' · '.join(meta_parts))}"
        "</div>",
        unsafe_allow_html=True,
    )

    image_col, message_col, table_col = st.columns([1.15, 1.15, 3.0], gap="small")

    with image_col:
        st.markdown("**발송 이미지**")
        image_paths = item["image_paths"]
        image_state_key = (
            f"weekly_send_image_index_{selected_year}_{week}_"
            f"{current_index}_{item['asset_key']}"
        )
        image_index = int(st.session_state.get(image_state_key, 0) or 0)
        if image_index < 0 or image_index >= len(image_paths):
            image_index = 0

        if len(image_paths) > 1:
            image_prev, image_count, image_next = st.columns([0.75, 1.0, 0.75], gap="small")
            if image_prev.button("◀", key=f"{image_state_key}_prev", use_container_width=True):
                image_index = (image_index - 1) % len(image_paths)
            if image_next.button("▶", key=f"{image_state_key}_next", use_container_width=True):
                image_index = (image_index + 1) % len(image_paths)
            image_count.markdown(
                f"<div style='text-align:center; padding-top:0.45rem; font-weight:800;'>"
                f"{image_index + 1} / {len(image_paths)}</div>",
                unsafe_allow_html=True,
            )
        st.session_state[image_state_key] = image_index

        image_path = image_paths[image_index] if image_paths else None
        if image_path is not None:
            try:
                modified_ns = image_path.stat().st_mtime_ns
            except OSError:
                modified_ns = 0
            mime, encoded = _encode_daily_image_cached(str(image_path), modified_ns)
            image_body = (
                f'<img src="data:{mime};base64,{encoded}" '
                f'alt="{_html.escape(image_path.name)}">'
            )
        else:
            image_body = (
                '<div class="asset-empty">images 폴더에<br>'
                + _html.escape(f"{item['asset_key']}로 연결되는 이미지가 없습니다.")
                + '</div>'
            )
        st.markdown(
            f'<div class="asset-card asset-image-card" style="height:390px; min-height:390px;">{image_body}</div>',
            unsafe_allow_html=True,
        )

    with message_col:
        # 왼쪽 이미지 화살표의 현재 카드에 맞는 문구 하나만 표시합니다.
        # MMS 단독 / RCS 단독 / MMS+RCS 병행 발송 모두 동일하게 처리합니다.
        message_bundle = extract_daily_send_message_bundle(
            messages_df, pd.DataFrame(), pd.DataFrame(item["send_rows"]),
            item["date"], item["time"], item["material"],
        )
        message_pages = daily_send_message_pages(message_bundle)
        message_title = "MMS 문구"
        if message_pages:
            message_index = daily_message_index_for_image(
                message_bundle, image_index, len(image_paths),
            )
            message_title, message_text = message_pages[message_index]
        else:
            # 원본 문구 시트가 없는 과거 발송분은 기존 MMS 문구 연결을 유지합니다.
            message_text = str(item["message_text"] or "").lstrip()
        st.markdown(f"**{message_title}**")
        if message_text:
            message_body = _html.escape(message_text).replace("\n", "<br>")
        else:
            message_body = (
                str(message_bundle.get("_diagnostic", "") or "").strip()
                or "연결된 MMS/RCS 문구가 없습니다."
            )
            message_body = _html.escape(message_body)
        st.markdown(
            '<div class="asset-card asset-message-card weekly-message-card" '
            'style="min-height:390px; max-height:390px; overflow-y:auto;">'
            f'{message_body}</div>',
            unsafe_allow_html=True,
        )

    with table_col:
        st.markdown("**상품 실적**")
        product_view = item["product_view"]
        if product_view.empty:
            st.info("해당 발송과 연결된 상품 실적이 없습니다.")
        else:
            render_weekly_product_grouped_table(
                product_view,
                product_view,
                height=390,
                total_labels={"합계"},
                total_bold_only=True,
                apply_amount_colors=False,
            )


@_weekly_fragment
def render_monthly_send_carousel(
    pw: pd.DataFrame,
    sw: pd.DataFrame,
    messages_df: pd.DataFrame | None,
    selected_year: int,
    selected_month: int,
    monthly_v2: bool = False,
    send_type: str = "전체",
) -> None:
    """월간실적에서 선택 기간의 발송별 이미지·문구·상품표를 주간실적과 동일한 UI로 표시합니다."""
    items = _build_weekly_send_carousel_items(pw, sw, messages_df)
    heading = f"{send_type} 발송 소재 · 문구" if send_type in {"MMS", "RCS"} else "발송 소재 · 문구"
    st.markdown(f'<div class="subsection-title">{heading}</div>', unsafe_allow_html=True)
    if not items:
        st.info(f"선택 기간의 {send_type} 발송 소재가 없습니다.")
        return

    state_key = f"monthly_send_carousel_index_{selected_year}_{selected_month}"
    current_index = int(st.session_state.get(state_key, 0) or 0)
    if current_index < 0 or current_index >= len(items):
        current_index = 0

    nav_prev, nav_center, nav_next = st.columns([0.75, 4.5, 0.75])
    if nav_prev.button("◀ 이전", key=f"{state_key}_prev", use_container_width=True):
        current_index = (current_index - 1) % len(items)
    if nav_next.button("다음 ▶", key=f"{state_key}_next", use_container_width=True):
        current_index = (current_index + 1) % len(items)
    st.session_state[state_key] = current_index

    item = items[current_index]
    date_text = item["date"].strftime("%Y-%m-%d") if pd.notna(item["date"]) else "-"
    meta_parts = [date_text, item["time"] or "-", item["material"] or "소재명 없음"]
    if item["target"]:
        meta_parts.append(item["target"])
    nav_center.markdown(
        "<div style='text-align:center; padding-top:0.5rem; font-weight:800;'>"
        f"{current_index + 1} / {len(items)} &nbsp;·&nbsp; {_html.escape(' · '.join(meta_parts))}"
        "</div>",
        unsafe_allow_html=True,
    )

    image_col, message_col, table_col = st.columns([1.15, 1.15, 3.0], gap="small")

    with image_col:
        st.markdown("**발송 이미지**")
        image_paths = item["image_paths"]
        image_state_key = (
            f"monthly_send_image_index_{selected_year}_{selected_month}_"
            f"{current_index}_{item['asset_key']}"
        )
        image_index = int(st.session_state.get(image_state_key, 0) or 0)
        if image_index < 0 or image_index >= len(image_paths):
            image_index = 0

        if len(image_paths) > 1:
            image_prev, image_count, image_next = st.columns([0.75, 1.0, 0.75], gap="small")
            if image_prev.button("◀", key=f"{image_state_key}_prev", use_container_width=True):
                image_index = (image_index - 1) % len(image_paths)
            if image_next.button("▶", key=f"{image_state_key}_next", use_container_width=True):
                image_index = (image_index + 1) % len(image_paths)
            image_count.markdown(
                f"<div style='text-align:center; padding-top:0.45rem; font-weight:800;'>"
                f"{image_index + 1} / {len(image_paths)}</div>",
                unsafe_allow_html=True,
            )
        st.session_state[image_state_key] = image_index

        image_path = image_paths[image_index] if image_paths else None
        if image_path is not None:
            try:
                modified_ns = image_path.stat().st_mtime_ns
            except OSError:
                modified_ns = 0
            mime, encoded = _encode_daily_image_cached(str(image_path), modified_ns)
            image_body = (
                f'<img src="data:{mime};base64,{encoded}" '
                f'alt="{_html.escape(image_path.name)}">'
            )
        else:
            image_body = (
                '<div class="asset-empty">images 폴더에<br>'
                + _html.escape(f"{item['asset_key']}로 연결되는 이미지가 없습니다.")
                + '</div>'
            )
        st.markdown(
            f'<div class="asset-card asset-image-card" style="height:390px; min-height:390px;">{image_body}</div>',
            unsafe_allow_html=True,
        )

    with message_col:
        # 월간실적도 일일/주간실적과 동일한 문구 시트의 날짜·시간대·캠페인
        # 매칭을 사용합니다. 같은 시각에 MMS+RCS가 함께 발송된 경우에도
        # 왼쪽 이미지 화살표의 순서에 맞춰 MMS / RCS 카드 1~3을 전환합니다.
        message_bundle = extract_daily_send_message_bundle(
            messages_df, pd.DataFrame(), pd.DataFrame(item["send_rows"]),
            item["date"], item["time"], item["material"],
        )
        message_pages = daily_send_message_pages(message_bundle)
        message_title = "MMS 문구"
        if message_pages:
            message_index = daily_message_index_for_image(
                message_bundle, image_index, len(image_paths),
            )
            message_title, message_text = message_pages[message_index]
        else:
            # 구형 문구 원본이 없을 때만 기존 MMS 추출 결과를 사용합니다.
            message_text = str(item["message_text"] or "").lstrip()
            if send_type == "RCS":
                message_text = ""
        st.markdown(f"**{message_title}**")
        if message_text:
            # 문구 시트가 셀 안 줄바꿈 대신 <br>을 포함해도 줄바꿈으로 보여줍니다.
            message_body = _html.escape(re.sub(r"<br\s*/?>", "\n", message_text, flags=re.I)).replace("\n", "<br>")
        else:
            message_body = _html.escape(
                str(message_bundle.get("_diagnostic", "") or "").strip()
                or "연결된 MMS/RCS 문구가 없습니다."
            )
        st.markdown(
            '<div class="asset-card asset-message-card weekly-message-card" '
            'style="min-height:390px; max-height:390px; overflow-y:auto;">'
            f'{message_body}</div>',
            unsafe_allow_html=True,
        )

    with table_col:
        st.markdown("**상품 실적**")
        product_view = item["product_view"]
        if product_view.empty:
            st.info("해당 발송과 연결된 상품 실적이 없습니다.")
        else:
            display_product_view = product_view.copy()
            if monthly_v2:
                display_product_view = display_product_view.drop(
                    columns=[
                        c for c in ["MD", "최저가 여부", "재편성"]
                        if c in display_product_view.columns
                    ]
                )
            render_weekly_product_grouped_table(
                display_product_view,
                display_product_view,
                height=390,
                total_labels={"합계"},
                total_bold_only=True,
                apply_amount_colors=False,
            )


def _build_weekly_core_bundle(
    selected_year: int,
    week: str,
    pw: pd.DataFrame,
    sw: pd.DataFrame,
) -> dict:
    """첫 화면에 필요한 주간 차트·상세표만 주차별로 한 번 계산한다."""
    return {
        "product_chart": weekly_product_chart(sw, pw),
        "send_chart": weekly_send_chart(sw),
        "big_table": category_summary_table(pw, first_col(pw, ["대카", "대카테고리", "대분류"]), week, selected_year),
        "mid_table": category_summary_table(pw, first_col(pw, ["중카", "중카테고리", "중분류"]), week, selected_year),
        "small_table": category_summary_table(
            pw,
            first_col(pw, ["소카", "소카테고리", "소분류", "세부카테고리"]),
            week,
            selected_year,
        ),
        "seg_table": grouped_send_table(sw, ["성별", "연령"]),
        "weekday_table": grouped_send_table(sw, ["요일"]),
        "time_table": grouped_send_table(sw, ["시간대"]),
        "rank_table": (lambda _rank_src: (
            _rank_src.assign(_send_run_key=_send_run_key_series(_rank_src)).groupby(
                [c for c in ["알파코드", "쇼라코드", "상품명"] if c in _rank_src.columns],
                as_index=False,
                dropna=False,
            ).agg(
                **({
                    "재편성": (
                        "재편성",
                        lambda values: " / ".join(
                            dict.fromkeys(
                                str(v).strip() for v in values
                                if pd.notna(v) and str(v).strip() not in ["", "nan", "None"]
                            )
                        ),
                    )
                } if "재편성" in _rank_src.columns else {}),
                발송횟수=("_send_run_key", "nunique"),
                주문건수=("주문건수", "sum"),
                주문수량=("주문수량", "sum"),
                주문금액=("주문금액", "sum"),
            ).sort_values("주문금액", ascending=False)
        ))(pw),
    }


def _build_weekly_analysis_bundle(
    products: pd.DataFrame,
    sends: pd.DataFrame,
    selected_year: int,
    week: str,
    pw: pd.DataFrame,
    sw: pd.DataFrame,
) -> dict:
    """상세 분석·추천·소싱 데이터는 사용자가 요청할 때만 계산한다."""
    fallback_used = False
    try:
        report = build_weekly_analysis(week, selected_year, pw, sw, products, sends)
    except Exception:
        report = _build_weekly_safe_fallback(week, selected_year, pw, sw)
        fallback_used = True

    week_end = pd.to_datetime(pw.get("_date"), errors="coerce").max() if not pw.empty else pd.NaT
    md_error = ""
    try:
        md_rec_df, md_src_df = _md_recommendation_tables(products, pw, week_end)
    except Exception as exc:
        md_rec_df, md_src_df = pd.DataFrame(), pd.DataFrame()
        md_error = type(exc).__name__

    detail_error = ""
    try:
        detail_report = build_weekly_detail_analysis(
            week, selected_year, pw, sw, products, sends
        )
    except Exception as exc:
        detail_report = ""
        detail_error = type(exc).__name__

    return {
        "report": report,
        "fallback_used": fallback_used,
        "md_rec_df": md_rec_df,
        "md_src_df": md_src_df,
        "md_error": md_error,
        "detail_report": detail_report,
        "detail_error": detail_error,
    }



def _target_age_short(age_value: str) -> str:
    s = str(age_value or "").strip()
    s = re.sub(r"\s*\([^)]*\)\s*", "", s).strip()
    return s or "-"


def _target_age_axis_label(age_value: str) -> str:
    """좁은 그래프용 연령 라벨: '50대 전반' -> '50대<br>전반'."""
    s = _target_age_short(age_value)
    m = re.match(r"^(\d+대)\s*(전반|후반|이상)?$", s)
    if m:
        decade, half = m.group(1), m.group(2)
        return f"{decade}<br>{half}" if half else decade
    parts = s.split()
    return "<br>".join(parts[:2]) if len(parts) >= 2 else s


def _target_age_sort_key(age_value: str) -> tuple:
    s = _target_age_short(age_value)
    m = re.search(r"(\d+)대", s)
    decade = int(m.group(1)) if m else (70 if "70" in s else 99)
    half = 0 if "전반" in s else (1 if "후반" in s else 2)
    return decade, half, s


def _target_response_summary(age_df: pd.DataFrame, region_df: pd.DataFrame) -> dict:
    src = age_df if age_df is not None and not age_df.empty else region_df
    if src is None or src.empty:
        return {"sent": 0.0, "success": 0.0, "uniq": 0.0, "success_rate": 0.0, "uctr": 0.0}
    sent = float(pd.to_numeric(src.get("발송건수", 0), errors="coerce").fillna(0).sum())
    success = float(pd.to_numeric(src.get("성공건수", 0), errors="coerce").fillna(0).sum())
    uniq = float(pd.to_numeric(src.get("클릭수(Uniq)", 0), errors="coerce").fillna(0).sum())
    return {
        "sent": sent,
        "success": success,
        "uniq": uniq,
        "success_rate": success / sent if sent else 0.0,
        "uctr": uniq / success if success else 0.0,
    }


def _target_gender_age_aggregate(age_df: pd.DataFrame, overall_uctr: float) -> pd.DataFrame:
    if age_df is None or age_df.empty:
        return pd.DataFrame()
    d = age_df.copy()
    grouped = d.groupby(["성별", "연령"], as_index=False, dropna=False).agg(
        발송건수=("발송건수", "sum"),
        성공건수=("성공건수", "sum"),
        클릭수_Uniq=("클릭수(Uniq)", "sum"),
    )
    grouped["CTR(Uniq)"] = grouped["클릭수_Uniq"].div(grouped["성공건수"].replace(0, pd.NA)).fillna(0)
    grouped["전체 대비"] = grouped["CTR(Uniq)"] - float(overall_uctr or 0)
    grouped["연령표시"] = grouped["연령"].map(_target_age_short)
    grouped["_age_sort"] = grouped["연령"].map(_target_age_sort_key)
    # 성·연령 구간은 일부 TOP만 추리지 않고 소재연령로우에 존재하는 행을 전부 유지합니다.
    # 화면 순서는 남성 전체 연령 → 여성 전체 연령로 고정해 비교가 쉽도록 합니다.
    gender_order = {"남성": 0, "남자": 0, "여성": 1, "여자": 1}
    grouped["_gender_sort"] = grouped["성별"].astype(str).str.strip().map(gender_order).fillna(9)
    return grouped.sort_values(["_gender_sort", "_age_sort", "성별"]).reset_index(drop=True)


def _target_gender_age_chart(age_stats: pd.DataFrame, overall_uctr: float, compact_x: bool = False) -> go.Figure:
    fig = go.Figure()
    if age_stats is None or age_stats.empty:
        return fig
    # 막대그래프는 실제 반응이 발생한 성·연령 구간만 표시합니다.
    # 표/전체 평균 계산은 기존 전체 데이터 기준을 유지합니다.
    plot = age_stats[pd.to_numeric(age_stats["CTR(Uniq)"], errors="coerce").fillna(0) > 0].copy()
    if plot.empty:
        return fig
    # 성별 정규화 후 반드시 남성 전체 연령 → 여성 전체 연령 순서로 고정합니다.
    plot["_gender_norm"] = plot["성별"].astype(str).str.strip().replace({"남자": "남성", "여자": "여성"})
    gender_rank = {"남성": 0, "여성": 1}
    plot["_gender_rank"] = plot["_gender_norm"].map(gender_rank).fillna(9)
    plot["_age_order"] = plot["연령"].map(_target_age_sort_key)
    plot = plot.sort_values(["_gender_rank", "_age_order", "성별"]).reset_index(drop=True)

    if compact_x:
        # 주간 그래프: 화면에는 연령만 표시하되 내부 카테고리는 성별까지 포함해
        # 남성 연령 전체가 끝난 뒤 여성 연령 전체가 이어지도록 분리합니다.
        plot["x_label"] = plot["연령"].map(_target_age_axis_label)
        plot["_x_key"] = plot["_gender_norm"] + "|" + plot["연령"].astype(str)
        x_order = plot["_x_key"].tolist()
        x_ticktext = plot["x_label"].tolist()
    else:
        plot["x_label"] = plot["성별"].astype(str) + "<br>" + plot["연령표시"].astype(str)
        plot["_x_key"] = plot["x_label"]
        x_order = plot["_x_key"].tolist()
        x_ticktext = None

    gender_specs = [("남성", "#2f6fec"), ("여성", "#ef4770")]
    for gender, color in gender_specs:
        sub = plot[plot["_gender_norm"].eq(gender)]
        if sub.empty:
            continue
        customdata = list(zip(
            sub["성공건수"], sub["클릭수_Uniq"], sub["_gender_norm"], sub["연령표시"]
        ))
        fig.add_trace(go.Bar(
            x=sub["_x_key"],
            y=sub["CTR(Uniq)"] * 100,
            name=gender,
            marker_color=color,
            text=[f"{v*100:.1f}%" for v in sub["CTR(Uniq)"]],
            textposition="outside",
            cliponaxis=False,
            customdata=customdata,
            hovertemplate="%{customdata[2]} %{customdata[3]}<br>CTR(Uniq) %{y:.1f}%<br>성공건수 %{customdata[0]:,.0f}<br>클릭수(Uniq) %{customdata[1]:,.0f}<extra></extra>",
        ))
    avg_pct = float(overall_uctr or 0) * 100
    fig.add_hline(
        y=avg_pct,
        line_dash="dash",
        line_color="#64748b",
        annotation_text=f"전체 평균 {avg_pct:.1f}%",
        annotation_position="top right",
    )
    ymax = max(float(plot["CTR(Uniq)"].max() * 100) * 1.22, avg_pct * 1.18, 8)
    fig.update_layout(
        height=410,
        margin=dict(l=30, r=20, t=40, b=70),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        barmode="group",
        legend=dict(orientation="h", x=0, y=1.12),
        xaxis=dict(
            categoryorder="array", categoryarray=x_order,
            tickmode="array" if compact_x else "auto",
            tickvals=x_order if compact_x else None,
            ticktext=x_ticktext if compact_x else None,
            tickangle=-28 if compact_x else 0,
            tickfont=dict(size=10, color="#000000" if compact_x else None),
            automargin=True,
        ),
        yaxis=dict(title="CTR(Uniq)", ticksuffix="%", range=[0, ymax], gridcolor="#e5e7eb"),
    )
    return fig


_TARGET_PROVINCE_CENTERS = {
    "서울": (37.5665, 126.9780), "경기": (37.35, 127.20), "인천": (37.4563, 126.7052),
    "강원": (37.72, 128.20), "충북": (36.80, 127.70), "충남": (36.52, 126.86),
    "대전": (36.3504, 127.3845), "세종": (36.48, 127.29), "경북": (36.50, 128.80),
    "대구": (35.8714, 128.6014), "경남": (35.28, 128.25), "부산": (35.1796, 129.0756),
    "울산": (35.5384, 129.3114), "전북": (35.72, 127.12), "전남": (34.88, 126.95),
    "광주": (35.1595, 126.8526), "광주전남": (35.00, 126.90), "제주": (33.4996, 126.5312),
}


def _target_region_point(province: str, district: str) -> tuple[float, float]:
    province = str(province or "").strip()
    district = str(district or "").strip()
    center = _TARGET_PROVINCE_CENTERS.get(province)
    if center is None:
        for key in _TARGET_PROVINCE_CENTERS:
            if key in province or province in key:
                center = _TARGET_PROVINCE_CENTERS[key]
                break
    if center is None:
        center = (36.2, 127.7)
    digest = hashlib.md5(f"{province}|{district}".encode("utf-8")).hexdigest()
    n1 = int(digest[:8], 16) / 0xFFFFFFFF
    n2 = int(digest[8:16], 16) / 0xFFFFFFFF
    # 시도 중심 주변에 지역별 대표 포인트를 안정적으로 분산합니다.
    lat_jitter = (n1 - 0.5) * (0.22 if province in {"서울", "부산", "대구", "대전", "인천", "울산", "세종"} else 0.55)
    lon_jitter = (n2 - 0.5) * (0.32 if province in {"서울", "부산", "대구", "대전", "인천", "울산", "세종"} else 0.80)
    return center[0] + lat_jitter, center[1] + lon_jitter


def _target_region_aggregate(region_df: pd.DataFrame, overall_uctr: float, min_success: int = 500) -> pd.DataFrame:
    if region_df is None or region_df.empty:
        return pd.DataFrame()
    d = region_df.copy()
    d["시도"] = d["시도"].fillna("").astype(str).str.strip()
    d["시군구"] = d["시군구"].fillna("").astype(str).str.strip()
    invalid = d["시군구"].str.contains(r"값없음|^_$|^-$|^nan$|^none$", case=False, regex=True, na=False)
    d = d[~invalid & d["시군구"].ne("")].copy()
    if d.empty:
        return pd.DataFrame()
    grouped = d.groupby(["시도", "시군구"], as_index=False, dropna=False).agg(
        발송건수=("발송건수", "sum"),
        성공건수=("성공건수", "sum"),
        클릭수_Uniq=("클릭수(Uniq)", "sum"),
    )
    grouped["CTR(Uniq)"] = grouped["클릭수_Uniq"].div(grouped["성공건수"].replace(0, pd.NA)).fillna(0)
    grouped["전체 대비"] = grouped["CTR(Uniq)"] - float(overall_uctr or 0)
    grouped["지역"] = (grouped["시도"].astype(str) + " " + grouped["시군구"].astype(str)).str.strip()
    eligible = grouped[grouped["성공건수"] >= int(min_success)].copy()
    if eligible.empty:
        eligible = grouped[grouped["성공건수"] > 0].copy()
    high_cut = float(overall_uctr or 0) + 0.005
    low_cut = max(float(overall_uctr or 0) - 0.005, 0.0)
    eligible["구간"] = "보통"
    eligible.loc[eligible["CTR(Uniq)"] >= high_cut, "구간"] = "높음"
    eligible.loc[eligible["CTR(Uniq)"] < low_cut, "구간"] = "낮음"
    coords = eligible.apply(lambda r: _target_region_point(r["시도"], r["시군구"]), axis=1)
    eligible["위도"] = [x[0] for x in coords]
    eligible["경도"] = [x[1] for x in coords]
    return eligible.reset_index(drop=True)


def _target_province_response_summary(region_df: pd.DataFrame) -> pd.DataFrame:
    """선택 기간의 시도별 성공건수·클릭수(Uniq)·CTR(Uniq)을 집계합니다.

    CTR(Uniq) = 클릭수(Uniq) / 성공건수이며, CTR(Uniq) 높은 순으로 정렬합니다.
    """
    columns = ["시도", "성공건수", "클릭수_Uniq", "CTR(Uniq)"]
    if region_df is None or region_df.empty:
        return pd.DataFrame(columns=columns)

    d = region_df.copy()
    d["시도"] = d["시도"].fillna("").astype(str).str.strip()
    d["시군구"] = d["시군구"].fillna("").astype(str).str.strip()
    invalid_province = d["시도"].str.contains(r"값없음|^_$|^-$|^nan$|^none$|합계|총\s*합계", case=False, regex=True, na=False)
    invalid_district = d["시군구"].str.contains(r"값없음|^_$|^-$|^nan$|^none$|합계|총\s*합계", case=False, regex=True, na=False)
    d = d[~invalid_province & ~invalid_district & d["시도"].ne("")].copy()
    if d.empty:
        return pd.DataFrame(columns=columns)

    grouped = d.groupby("시도", as_index=False, dropna=False).agg(
        성공건수=("성공건수", "sum"),
        클릭수_Uniq=("클릭수(Uniq)", "sum"),
    )
    grouped = grouped[grouped["성공건수"] > 0].copy()
    if grouped.empty:
        return pd.DataFrame(columns=columns)

    grouped["CTR(Uniq)"] = grouped["클릭수_Uniq"].div(
        grouped["성공건수"].replace(0, pd.NA)
    ).fillna(0)
    return grouped.sort_values(
        ["CTR(Uniq)", "클릭수_Uniq", "성공건수", "시도"],
        ascending=[False, False, False, True],
    ).reset_index(drop=True)[columns]


def _target_region_map(
    region_stats: pd.DataFrame,
    overall_uctr: float,
    *,
    show_labels: bool = True,
    province_summary: pd.DataFrame | None = None,
    show_overall_delta: bool = True,
) -> go.Figure:
    show_province_table = province_summary is not None and isinstance(province_summary, pd.DataFrame) and not province_summary.empty
    if show_province_table:
        fig = make_subplots(
            rows=1, cols=2,
            specs=[[{"type": "geo"}, {"type": "table"}]],
            # 우측 표가 차트 오른쪽 경계에 붙어 테두리가 잘리지 않도록
            # 지도/표 영역을 약간 여유 있게 배분합니다.
            column_widths=[0.62, 0.36],
            horizontal_spacing=0.02,
        )
    else:
        fig = go.Figure()

    if region_stats is None or region_stats.empty:
        return fig

    color_map = {"높음": "#ef4444", "보통": "#f9a8d4", "낮음": "#60a5fa"}
    order = ["높음", "보통", "낮음"]
    max_success = max(float(region_stats["성공건수"].max()), 1.0)

    for bucket in order:
        sub = region_stats[region_stats["구간"].eq(bucket)].copy()
        if sub.empty:
            continue
        sizes = 9 + 10 * (sub["성공건수"].astype(float) / max_success).pow(0.5)
        trace_kwargs = dict(
            lon=sub["경도"],
            lat=sub["위도"],
            mode="markers+text" if show_labels else "markers",
            name=bucket,
            marker=dict(
                size=sizes, color=color_map[bucket], opacity=0.85,
                line=dict(color="#ffffff", width=1),
            ),
            customdata=list(zip(
                sub["지역"],
                sub["성공건수"],
                sub["클릭수_Uniq"],
                sub["CTR(Uniq)"] * 100,
                sub["전체 대비"] * 100,
            )),
            hovertemplate=(
                "%{customdata[0]}<br>"
                "성공건수 %{customdata[1]:,.0f}<br>"
                "클릭수(Uniq) %{customdata[2]:,.0f}<br>"
                "CTR(Uniq) %{customdata[3]:.1f}%"
                + ("<br>전체 대비 %{customdata[4]:+.1f}%p" if show_overall_delta else "")
                + "<extra></extra>"
            ),
        )
        if show_labels:
            trace_kwargs.update(
                text=sub["시군구"],
                textposition="top center",
                textfont=dict(size=9, color="#334155"),
            )
        trace = go.Scattergeo(**trace_kwargs)
        if show_province_table:
            fig.add_trace(trace, row=1, col=1)
        else:
            fig.add_trace(trace)

    if show_province_table:
        province_view = province_summary.copy().reset_index(drop=True)
        # 순위 번호 없이 시도명만 표시
        province_view["시도표시"] = province_view["시도"].astype(str)
        province_view["성공표시"] = province_view["성공건수"].map(lambda x: f"{int(round(float(x))):,}")
        province_view["클릭표시"] = province_view["클릭수_Uniq"].map(lambda x: f"{int(round(float(x))):,}")
        province_view["CTR표시"] = province_view["CTR(Uniq)"].map(lambda x: f"{float(x)*100:.1f}%")
        # 주간 지도(430px) 안에서 표가 스크롤 없이 한 번에 보이되
        # 행이 지나치게 눌리거나 아래쪽 빈 공간이 남지 않도록 실제 domain 높이에 맞춥니다.
        province_rows = max(len(province_view), 1)
        province_header_height = 22
        province_table_target_height = 399.0
        province_cell_height = max(
            18.0,
            min(22.2, (province_table_target_height - province_header_height) / province_rows),
        )

        fig.add_trace(
            go.Table(
                columnwidth=[1.02, 1.18, 1.20, 1.10],
                header=dict(
                    values=["<b>시도</b>", "<b>성공건수</b>", "<b>클릭수(Uniq)</b>", "<b>CTR(Uniq)</b>"],
                    align=["center", "center", "center", "center"],
                    fill_color="#f5f8fc",
                    line_color="#e4e8ef",
                    font=dict(color="#000000", size=12.0),
                    height=province_header_height,
                ),
                cells=dict(
                    values=[
                        province_view["시도표시"],
                        province_view["성공표시"],
                        province_view["클릭표시"],
                        province_view["CTR표시"],
                    ],
                    align=["center", "center", "center", "center"],
                    fill_color="#ffffff",
                    line_color="#edf0f4",
                    # 시도명은 12 유지, 수치만 살짝 크게 표시
                    font=dict(color="#000000", size=[12.0, 12.4, 12.4, 12.6]),
                    height=province_cell_height,
                ),
            ),
            row=1, col=2,
        )
        # 지도/표 모두 바깥 경계선이 SVG 끝에 닿지 않도록 사방에 안전 여백을 둡니다.
        # 표의 오른쪽/상하 테두리와 지도의 외곽이 잘리는 현상을 동시에 방지합니다.
        fig.data[-1].domain = dict(x=[0.625, 0.96], y=[0.018, 0.982])
        fig.layout.geo.domain = dict(x=[0.012, 0.605], y=[0.018, 0.982])

    avg_pct = float(overall_uctr or 0) * 100
    if show_province_table:
        fig.update_geos(
            projection_type="mercator",
            showland=True, landcolor="#f8fafc",
            showocean=True, oceancolor="#ffffff",
            showcountries=True, countrycolor="#cbd5e1",
            showcoastlines=True, coastlinecolor="#cbd5e1",
            lonaxis_range=[124.3, 130.7], lataxis_range=[33.0, 39.2],
            resolution=50,
            row=1, col=1,
        )
    else:
        fig.update_geos(
            projection_type="mercator",
            showland=True, landcolor="#f8fafc",
            showocean=True, oceancolor="#ffffff",
            showcountries=True, countrycolor="#cbd5e1",
            showcoastlines=True, coastlinecolor="#cbd5e1",
            lonaxis_range=[124.3, 130.7], lataxis_range=[33.0, 39.2],
            resolution=50,
        )

    fig.update_layout(
        height=560,
        # 주간 지역분포도 + 시도표의 바깥 테두리가 차트 컨테이너에 잘리지 않도록 여백 확보
        margin=dict(
            l=8 if show_province_table else 0,
            r=36 if show_province_table else 0,
            t=14 if show_province_table else 10,
            b=8 if show_province_table else 0,
        ),
        paper_bgcolor="#ffffff",
        # 지도 위 휠 스크롤로 확대/축소, 드래그는 이동용
        dragmode="pan",
        uirevision="weekly_region_geo",
        legend=dict(
            orientation="h", x=0.02, y=0.02,
            title=f"전체 평균 {avg_pct:.1f}% · ±0.5%p 기준",
        ),
    )
    return fig

def _target_rank_table(df: pd.DataFrame, top: bool = True, n: int = 5) -> pd.DataFrame:
    columns = ["순위", "지역", "성공건수", "클릭수(Uniq)", "CTR(Uniq)", "전체 대비", "구간"]
    if df is None or df.empty:
        return pd.DataFrame(columns=columns)
    view = df.sort_values("CTR(Uniq)", ascending=not top).head(n).copy()
    view.insert(0, "순위", range(1, len(view) + 1))
    view["성공건수"] = view["성공건수"].map(lambda x: f"{int(x):,}")
    view["클릭수(Uniq)"] = view["클릭수_Uniq"].map(lambda x: f"{int(x):,}")
    view["CTR(Uniq)"] = view["CTR(Uniq)"].map(lambda x: f"{float(x)*100:.1f}%")
    view["전체 대비"] = view["전체 대비"].map(lambda x: f"{'▲' if x > 0 else ('▼' if x < 0 else '-')} {abs(float(x))*100:.1f}%p")
    return view[columns]


def _target_age_table(age_stats: pd.DataFrame) -> pd.DataFrame:
    if age_stats is None or age_stats.empty:
        return pd.DataFrame()
    view = age_stats.sort_values("CTR(Uniq)", ascending=False).reset_index(drop=True).copy()
    view.insert(0, "순위", range(1, len(view) + 1))
    view["연령"] = view["연령"].map(_target_age_short)
    view["성공건수"] = view["성공건수"].map(lambda x: f"{int(x):,}")
    view["클릭수(Uniq)"] = view["클릭수_Uniq"].map(lambda x: f"{int(x):,}")
    view["CTR(Uniq)"] = view["CTR(Uniq)"].map(lambda x: f"{float(x)*100:.1f}%")
    view["전체 대비"] = view["전체 대비"].map(lambda x: f"{'▲' if x > 0 else ('▼' if x < 0 else '-')} {abs(float(x))*100:.1f}%p")
    return view[["순위", "성별", "연령", "성공건수", "클릭수(Uniq)", "CTR(Uniq)", "전체 대비"]]



def _daily_campaign_variant(value) -> str:
    """캠페인명 시작값(v1_, v2_ ...)을 일일 발송 통계 구분값으로 반환합니다."""
    campaign_name = str(value or "").strip()
    matched = re.match(r"^(v\d+)(?:_|$)", campaign_name, flags=re.IGNORECASE)
    return matched.group(1).lower() if matched else ""


def _daily_response_time_key(value) -> str:
    s = str(value or "").strip()
    if not s:
        return ""
    m = re.search(r"(\d{1,2})\s*:\s*(\d{2})", s)
    if m:
        return f"{int(m.group(1)):02d}:{int(m.group(2)):02d}"
    digits = re.sub(r"\D", "", s)
    if len(digits) in {3, 4}:
        digits = digits.zfill(4)
        return f"{digits[:2]}:{digits[2:]}"
    return s


def _daily_response_select_rows(
    raw_df: pd.DataFrame,
    selected_date,
    time_value: str,
) -> pd.DataFrame:
    if raw_df is None or not isinstance(raw_df, pd.DataFrame) or raw_df.empty or "_date" not in raw_df.columns:
        return pd.DataFrame()
    day = pd.Timestamp(selected_date).normalize()
    d = raw_df[pd.to_datetime(raw_df["_date"], errors="coerce").dt.normalize().eq(day)].copy()
    if d.empty:
        return d

    if not time_value:
        return pd.DataFrame()
    if "시간대" in d.columns:
        target_time = _daily_response_time_key(time_value)
        d = d[d["시간대"].map(_daily_response_time_key).eq(target_time)]
    return d.copy()


def _daily_material_response_bundle(
    selected_date,
    time_value: str,
    material_age_raw: pd.DataFrame,
    material_region_raw: pd.DataFrame,
) -> dict:
    """실제 발송일·시간대의 소재 반응 원본을 KPI/차트/표에서 공통 사용합니다."""
    age_selected = _daily_response_select_rows(material_age_raw, selected_date, time_value)
    region_selected = _daily_response_select_rows(material_region_raw, selected_date, time_value)
    if age_selected.empty and region_selected.empty:
        return {
            "available": False,
            "summary": {"sent": 0.0, "success": 0.0, "uniq": 0.0, "success_rate": 0.0, "uctr": 0.0},
            "age_selected": age_selected,
            "region_selected": region_selected,
            "age_stats": pd.DataFrame(),
            "region_stats": pd.DataFrame(),
        }
    summary = _target_response_summary(age_selected, region_selected)
    return {
        "available": True,
        "summary": summary,
        "age_selected": age_selected,
        "region_selected": region_selected,
        "age_stats": _target_gender_age_aggregate(age_selected, summary["uctr"]),
        "region_stats": _target_region_aggregate(region_selected, summary["uctr"], min_success=500),
    }


def render_daily_material_response_analysis(
    selected_date,
    time_value: str,
    material_age_raw: pd.DataFrame,
    material_region_raw: pd.DataFrame,
    key_prefix: str,
    response_bundle: dict | None = None,
) -> None:
    """일일실적에서 성·연령과 지역 반응을 압축 배치합니다. 전체 KPI는 상단 캠페인 카드에서 표시합니다."""
    bundle = response_bundle or _daily_material_response_bundle(
        selected_date, time_value, material_age_raw, material_region_raw
    )
    if not bundle.get("available"):
        return

    summary = bundle["summary"]
    age_selected = bundle["age_selected"]
    region_selected = bundle["region_selected"]
    age_stats = bundle["age_stats"]
    region_stats = bundle["region_stats"]
    province_stats = _target_province_response_summary(region_selected)

    st.markdown('<div class="subsection-title">성별·연령별 반응 분포</div>', unsafe_allow_html=True)
    if age_stats.empty:
        st.info("선택한 소재의 소재연령로우 데이터가 없습니다.")
    else:
        age_chart_col, age_table_col = st.columns([1.2, 1.0], gap="medium")
        with age_chart_col:
            age_fig = _target_gender_age_chart(age_stats, summary["uctr"])
            age_fig.update_layout(height=370, margin=dict(l=30, r=15, t=38, b=58))
            st.plotly_chart(
                age_fig, use_container_width=True, config={"displayModeBar": False},
                key=f"{key_prefix}_age_chart",
            )
            st.caption("남성=파랑 / 여성=빨강 · 점선=해당 소재 전체 CTR(Uniq) 평균")
        with age_table_col:
            age_table = _target_age_table(age_stats)
            selectable_dataframe(
                age_table, key=f"{key_prefix}_age_table", use_container_width=True,
                hide_index=True, height=370,
            )

    st.markdown('<div class="subsection-title">지역별 반응 분포</div>', unsafe_allow_html=True)
    if region_selected.empty:
        st.info("선택한 소재의 소재지역로우 데이터가 없습니다.")
    elif region_stats.empty:
        st.info("분석 가능한 지역 데이터가 없습니다.")
    else:
        map_col, rank_col = st.columns([1.3, 1.0], gap="medium")
        with map_col:
            region_fig = _target_region_map(
                region_stats,
                summary["uctr"],
                show_labels=False,
                province_summary=province_stats,
                show_overall_delta=False,
            )
            region_fig = _weekly_black_plotly_text(region_fig)
            region_fig.update_layout(height=430, margin=dict(l=6, r=12, t=8, b=6))
            st.plotly_chart(
                region_fig,
                use_container_width=True,
                config={
                    "scrollZoom": True,
                    "displayModeBar": False,
                    "displaylogo": False,
                    "responsive": True,
                    "doubleClick": "reset",
                },
                key=f"{key_prefix}_region_map",
            )
            st.caption("높음=빨강 / 보통=분홍 / 낮음=파랑 · 지역명은 마우스 오버 시 표시 · 지도 위에서 마우스 휠로 확대/축소 · 시도표는 CTR(Uniq) 높은 순")
        with rank_col:
            st.markdown("**지역 TOP5 · LOW5**")
            st.markdown('<div class="daily-response-rank-title top">TOP5</div>', unsafe_allow_html=True)
            top5 = _target_rank_table(region_stats, top=True, n=5)
            selectable_dataframe(
                top5, key=f"{key_prefix}_region_top5", use_container_width=True,
                hide_index=True, height=168, row_height=26,
            )
            st.markdown('<div class="daily-response-rank-title low">LOW5</div>', unsafe_allow_html=True)
            low5 = _target_rank_table(region_stats, top=False, n=5)
            selectable_dataframe(
                low5, key=f"{key_prefix}_region_low5", use_container_width=True,
                hide_index=True, height=168, row_height=26,
            )
            st.caption("지역 순위는 성공건수 500건 이상을 기본 분석 대상으로 사용하며, 없으면 성공건수 1건 이상으로 자동 확장")


def render_weekly_material_response_analysis(
    week_start,
    week_end,
    material_age_raw: pd.DataFrame,
    material_region_raw: pd.DataFrame,
    key_prefix: str,
) -> None:
    """선택 주차 전체 소재의 성·연령/지역 반응 분포를 한 줄로 요약 표시합니다."""
    start_ts = pd.to_datetime(week_start, errors="coerce")
    end_ts = pd.to_datetime(week_end, errors="coerce")
    if pd.isna(start_ts) or pd.isna(end_ts):
        return
    start_ts = start_ts.normalize()
    end_ts = end_ts.normalize()

    def _weekly_raw_slice(raw: pd.DataFrame) -> pd.DataFrame:
        if raw is None or raw.empty or "_date" not in raw.columns:
            return pd.DataFrame()
        dates = pd.to_datetime(raw["_date"], errors="coerce").dt.normalize()
        return raw.loc[dates.notna() & dates.between(start_ts, end_ts, inclusive="both")].copy()

    age_selected = _weekly_raw_slice(material_age_raw)
    region_selected = _weekly_raw_slice(material_region_raw)
    if age_selected.empty and region_selected.empty:
        return

    summary = _target_response_summary(age_selected, region_selected)
    age_stats = _target_gender_age_aggregate(age_selected, summary["uctr"])
    region_stats = _target_region_aggregate(region_selected, summary["uctr"], min_success=500)
    province_stats = _target_province_response_summary(region_selected)

    # 별도 '주간 소재 반응 분포' 제목 없이 분석 항목을 바로 노출
    age_col, region_map_col, region_rank_col = st.columns([1.15, 1.15, 1.0], gap="medium")

    with age_col:
        st.markdown("**성별·연령별 반응 분포**")
        if age_stats.empty:
            st.info("선택 주차의 소재연령로우 데이터가 없습니다.")
        else:
            age_fig = _target_gender_age_chart(age_stats, summary["uctr"], compact_x=True)
            age_fig = _weekly_black_plotly_text(age_fig)
            age_fig.update_layout(height=430, margin=dict(l=30, r=15, t=42, b=95))
            st.plotly_chart(
                age_fig,
                use_container_width=True,
                config={"displayModeBar": False},
                key=f"{key_prefix}_weekly_age_chart",
            )
            st.caption("CTR(Uniq) 0% 초과 구간만 표시 · 남성=파랑 / 여성=빨강 · 점선=주간 전체 평균")

    with region_map_col:
        st.markdown("**지역별 반응 분포**")
        if region_selected.empty:
            st.info("선택 주차의 소재지역로우 데이터가 없습니다.")
        elif region_stats.empty:
            st.info("분석 가능한 지역 데이터가 없습니다.")
        else:
            region_fig = _target_region_map(
                region_stats,
                summary["uctr"],
                show_labels=False,
                province_summary=province_stats,
                show_overall_delta=False,
            )
            region_fig = _weekly_black_plotly_text(region_fig)
            # 430px 안에서 지도/시도표가 끝까지 보이면서 외곽선도 잘리지 않도록 여백을 최소화합니다.
            region_fig.update_layout(height=430, margin=dict(l=6, r=12, t=8, b=6))
            st.plotly_chart(
                region_fig,
                use_container_width=True,
                config={
                    # 지도 위에 마우스를 둔 채 휠 스크롤하면 확대/축소
                    "scrollZoom": True,
                    "displayModeBar": False,
                    "displaylogo": False,
                    "responsive": True,
                    "doubleClick": "reset",
                },
                key=f"{key_prefix}_weekly_region_map",
            )
            st.caption("높음=빨강 / 보통=분홍 / 낮음=파랑 · 지역명은 마우스 오버 시 표시 · 지도 위에서 마우스 휠로 확대/축소 · 시도표는 CTR(Uniq) 높은 순")

    with region_rank_col:
        st.markdown("**지역 TOP5 · LOW5**")
        if region_selected.empty:
            st.info("선택 주차의 소재지역로우 데이터가 없습니다.")
        elif region_stats.empty:
            st.info("분석 가능한 지역 데이터가 없습니다.")
        else:
            st.markdown('<div class="daily-response-rank-title top">TOP5</div>', unsafe_allow_html=True)
            weekly_top5 = _target_rank_table(region_stats, top=True, n=5)
            selectable_dataframe(
                weekly_top5,
                key=f"{key_prefix}_weekly_region_top5",
                use_container_width=True,
                hide_index=True,
                height=168,
                row_height=26,
            )
            st.markdown('<div class="daily-response-rank-title low">LOW5</div>', unsafe_allow_html=True)
            weekly_low5 = _target_rank_table(region_stats, top=False, n=5)
            selectable_dataframe(
                weekly_low5,
                key=f"{key_prefix}_weekly_region_low5",
                use_container_width=True,
                hide_index=True,
                height=168,
                row_height=26,
            )
            st.caption("지역 순위는 성공건수 500건 이상을 기본 분석 대상으로 사용하며, 없으면 성공건수 1건 이상으로 자동 확장")


def render_home_material_response_analysis(
    applied_sends: pd.DataFrame,
    material_age_raw: pd.DataFrame,
    material_region_raw: pd.DataFrame,
    key_prefix: str,
) -> None:
    """Home 조건에 남은 소재 시트의 발송일·시간대와 같은 반응 데이터만 사용합니다."""
    if applied_sends is None or applied_sends.empty or "_date" not in applied_sends.columns:
        st.info("적용된 분석 조건에 해당하는 반응 데이터가 없습니다.")
        return

    applied_dates = pd.to_datetime(
        applied_sends["_date"], errors="coerce"
    ).dt.normalize().dropna().unique()
    if len(applied_dates) == 0:
        st.info("적용된 분석 조건에 해당하는 반응 데이터가 없습니다.")
        return

    applied_date_index = pd.DatetimeIndex(applied_dates)
    applied_time_series = (
        applied_sends["시간대"].map(_v4482_time_key)
        if "시간대" in applied_sends.columns else pd.Series("", index=applied_sends.index)
    )
    applied_pairs = set(zip(
        pd.to_datetime(applied_sends["_date"], errors="coerce").dt.strftime("%Y-%m-%d"),
        applied_time_series,
    ))
    applied_pairs = {(day, time) for day, time in applied_pairs if day and time}

    def _home_raw_slice(raw: pd.DataFrame) -> pd.DataFrame:
        if raw is None or raw.empty or "_date" not in raw.columns:
            return pd.DataFrame()
        if not applied_pairs:
            return pd.DataFrame()
        raw_dates = pd.to_datetime(raw["_date"], errors="coerce").dt.normalize()
        mask = raw_dates.notna() & raw_dates.isin(applied_date_index)
        if "시간대" in raw.columns:
            raw_pairs = pd.Series(list(zip(
                raw_dates.dt.strftime("%Y-%m-%d"),
                raw["시간대"].map(_v4482_time_key),
            )), index=raw.index)
            mask &= raw_pairs.isin(applied_pairs)
        return raw.loc[mask].copy()

    age_selected = _home_raw_slice(material_age_raw)
    region_selected = _home_raw_slice(material_region_raw)
    if age_selected.empty and region_selected.empty:
        st.info("적용된 분석 조건의 날짜에 해당하는 소재연령로우·소재지역로우 데이터가 없습니다.")
        return

    summary = _target_response_summary(age_selected, region_selected)
    age_stats = _target_gender_age_aggregate(age_selected, summary["uctr"])
    region_stats = _target_region_aggregate(region_selected, summary["uctr"], min_success=500)
    province_stats = _target_province_response_summary(region_selected)

    age_col, region_map_col, region_rank_col = st.columns([1.15, 1.15, 1.0], gap="medium")

    with age_col:
        st.markdown("**성별·연령별 반응 분포**")
        if age_stats.empty:
            st.info("적용된 분석 조건의 소재연령로우 데이터가 없습니다.")
        else:
            age_fig = _target_gender_age_chart(age_stats, summary["uctr"], compact_x=True)
            age_fig = _weekly_black_plotly_text(age_fig)
            age_fig.update_layout(height=430, margin=dict(l=30, r=15, t=42, b=95))
            st.plotly_chart(
                age_fig,
                use_container_width=True,
                config={"displayModeBar": False},
                key=f"{key_prefix}_home_age_chart",
            )
            st.caption("CTR(Uniq) 0% 초과 구간만 표시 · 남성=파랑 / 여성=빨강 · 점선=분석기간 전체 평균")

    with region_map_col:
        st.markdown("**지역별 반응 분포**")
        if region_selected.empty:
            st.info("적용된 분석 조건의 소재지역로우 데이터가 없습니다.")
        elif region_stats.empty:
            st.info("분석 가능한 지역 데이터가 없습니다.")
        else:
            region_fig = _target_region_map(
                region_stats,
                summary["uctr"],
                show_labels=False,
                province_summary=province_stats,
            )
            region_fig = _weekly_black_plotly_text(region_fig)
            region_fig.update_layout(height=430, margin=dict(l=6, r=12, t=8, b=6))
            st.plotly_chart(
                region_fig,
                use_container_width=True,
                config={
                    "scrollZoom": True,
                    "displayModeBar": False,
                    "displaylogo": False,
                    "responsive": True,
                    "doubleClick": "reset",
                },
                key=f"{key_prefix}_home_region_map",
            )
            st.caption("높음=빨강 / 보통=분홍 / 낮음=파랑 · 지역명은 마우스 오버 시 표시 · 지도 위에서 마우스 휠로 확대/축소 · 시도표는 CTR(Uniq) 높은 순")

    with region_rank_col:
        st.markdown("**지역 TOP5 · LOW5**")
        if region_selected.empty:
            st.info("적용된 분석 조건의 소재지역로우 데이터가 없습니다.")
        elif region_stats.empty:
            st.info("분석 가능한 지역 데이터가 없습니다.")
        else:
            st.markdown('<div class="daily-response-rank-title top">TOP5</div>', unsafe_allow_html=True)
            home_top5 = _target_rank_table(region_stats, top=True, n=5)
            selectable_dataframe(
                home_top5,
                key=f"{key_prefix}_home_region_top5",
                use_container_width=True,
                hide_index=True,
                height=168,
                row_height=26,
            )
            st.markdown('<div class="daily-response-rank-title low">LOW5</div>', unsafe_allow_html=True)
            home_low5 = _target_rank_table(region_stats, top=False, n=5)
            selectable_dataframe(
                home_low5,
                key=f"{key_prefix}_home_region_low5",
                use_container_width=True,
                hide_index=True,
                height=168,
                row_height=26,
            )
            st.caption("지역 순위는 성공건수 500건 이상을 기본 분석 대상으로 사용하며, 없으면 성공건수 1건 이상으로 자동 확장")


def _target_overview_ad_flags(df: pd.DataFrame) -> tuple[pd.Series, bool]:
    """광고 구분이 있는 원본 열/명시된 캠페인 표기만 인정합니다.

    광고 여부 정보 자체가 없는 경우 광고 실적을 임의로 0으로 산정하지 않습니다.
    """
    is_ad = pd.Series(False, index=df.index, dtype=bool)
    has_info = False
    flag_columns = [
        "광고여부", "광고 여부", "광고구분", "광고 구분", "광고유형", "광고 유형",
        "광고캠페인", "광고 캠페인", "광고", "유무료", "유/무료",
    ]
    positive = {"Y", "YES", "TRUE", "1", "광고", "유료", "유료광고", "AD", "PAID", "SPONSORED"}
    for col in flag_columns:
        if col not in df.columns:
            continue
        raw = df[col].fillna("").astype(str).str.strip()
        upper = raw.str.upper()
        if raw.ne("").any():
            has_info = True
        identified = upper.isin(positive) | raw.str.contains(r"광고|유료", regex=True, na=False)
        identified &= ~raw.str.contains(r"비광고|광고\s*아님|광고\s*제외", regex=True, na=False)
        is_ad |= identified
    # 별도 광고 열이 없는 RAW에서도 명시적인 [광고]/광고캠페인/AD 표기를 활용합니다.
    for col in ["캠페인명", "캠페인", "소재", "소재명", "발송명", "메시지명"]:
        if col not in df.columns:
            continue
        value = df[col].fillna("").astype(str)
        marked = value.str.contains(r"광고|(?<![A-Za-z])\[?AD\]?(?![A-Za-z])", case=False, regex=True, na=False)
        marked &= ~value.str.contains(r"비광고|광고\s*아님|광고\s*제외", regex=True, na=False)
        if marked.any():
            has_info = True
            is_ad |= marked
    return is_ad, has_info


def _target_composition_stats_by_group(
    target_products: pd.DataFrame | None,
) -> dict[str, dict[str, str]]:
    """상품 구성 비교와 동일한 원본 상품 행 기준으로 타겟별 개수·비중을 표시합니다."""
    categories = [
        "최저가 미확보 상품", "300만원 이상 상품", "100만원 미만 상품",
        "재편성", "유사신규 / 신규(타겟)", "신규",
    ]
    target_names = ["전체", "3040 남성", "5060 남성", "3040 여성", "5060 여성"]
    empty_result = {name: {category: "-" for category in categories} for name in target_names}
    if target_products is None or target_products.empty:
        return empty_result

    work = target_products.copy()
    gender = work.get("성별", pd.Series("", index=work.index)).fillna("").astype(str).str.strip()
    gender = gender.replace({"남": "남성", "여": "여성"})
    age = work.get("연령", pd.Series("", index=work.index)).map(clean_identifier_value)
    work["_target_composition_name"] = (age + " " + gender).str.strip()

    for name in target_names:
        part = work if name == "전체" else work.loc[work["_target_composition_name"].eq(name)]
        if part.empty:
            # 타겟에 편성 상품이 없는 것은 0개이며, 비중 분모가 없어 '-'로 표시합니다.
            empty_result[name] = {category: "0개 (-)" for category in categories}
            continue
        # 공용 상품 구성 비교 메뉴와 동일한 300만원/100만원/최저가/구분 분류 함수를 이용합니다.
        metrics = _product_mix_period_metrics(part, pd.DataFrame(), set())
        empty_result[name] = {
            category: (
                f"{int(metrics.get(("유사신규" if category == "유사신규 / 신규(타겟)" else category) + "_개수", 0)):,}개 "
                f"({float(metrics.get(("유사신규" if category == "유사신규 / 신규(타겟)" else category) + "_비중", 0.0)):.1f}%)"
            )
            for category in categories
        }
    return empty_result


def _build_target_overview_table(
    target_sends: pd.DataFrame, target_products: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, bool]:
    """기간/월별 타겟 주요 성과 11개 지표를 동일한 원천 합계 기준으로 계산합니다.

    CTR = 유니크 클릭수 / 발송 성공 건수, CVR = 주문건수 / 유니크 클릭수.
    발송횟수는 기존 메뉴와 동일하게 실제 발송일·시간대를 중복 제거합니다.
    두 번째 반환값은 기존 호출부 호환을 위해 유지합니다(광고 지표 제거).
    """
    headings = ["전체", "3040 남성", "5060 남성", "3040 여성", "5060 여성"]
    metric_rows = [
        "발송횟수", "주문금액", "주문건수", "1회 주문금액", "1회 주문건수",
        "발송건수", "클릭수", "CTR", "CVR", "SPM", "객단가",
        "최저가 미확보 상품", "300만원 이상 상품", "100만원 미만 상품",
        "재편성", "유사신규 / 신규(타겟)", "신규",
    ]
    output = pd.DataFrame({"지표": metric_rows})
    if target_sends is None or target_sends.empty:
        for heading in headings:
            output[heading] = "-"
        return output, False

    d = target_sends.copy()
    d["_target_run_key"] = _send_run_key_series(d)
    genders = d["성별"] if "성별" in d.columns else pd.Series("", index=d.index)
    ages = d["연령"] if "연령" in d.columns else pd.Series("", index=d.index)
    genders = genders.fillna("").astype(str).str.strip().replace({"남": "남성", "여": "여성"})
    ages = ages.map(clean_identifier_value)
    d["_target_label"] = (ages + " " + genders).str.strip()

    sent_col = first_col(d, ["발송 성공 건수", "총 발송 건수"])
    click_col = first_col(d, ["클릭 수(uniq)", "클릭 수"])

    def total(frame: pd.DataFrame, col: str | None) -> float:
        if not col or col not in frame.columns:
            return 0.0
        return float(pd.to_numeric(frame[col], errors="coerce").fillna(0).sum())

    def per_send(numerator: float, runs: int, unit: str) -> str:
        return f"{numerator / runs:,.0f}{unit}" if runs > 0 else "-"

    total_runs = int(d["_target_run_key"].nunique())
    composition = _target_composition_stats_by_group(target_products)
    for heading in headings:
        subset = d if heading == "전체" else d.loc[d["_target_label"].eq(heading)]
        runs = int(subset["_target_run_key"].nunique())
        amount = total(subset, "주문금액")
        orders = total(subset, "주문건수")
        sent = total(subset, sent_col)
        clicks = total(subset, click_col)
        output[heading] = [
            f"{runs:,}회 ({runs / total_runs * 100:.1f}%)" if total_runs else "-",
            f"{amount:,.0f}원",
            f"{orders:,.0f}건",
            per_send(amount, runs, "원"),
            per_send(orders, runs, "건"),
            f"{sent:,.0f}건",
            f"{clicks:,.0f}회",
            f"{clicks / sent * 100:.1f}%" if sent > 0 else "-",
            f"{orders / clicks * 100:.1f}%" if clicks > 0 else "-",
            f"{amount / sent:.1f}원" if sent > 0 else "-",
            f"{amount / orders:,.0f}원" if orders > 0 else "-",
            *[composition[heading][category] for category in [
                "최저가 미확보 상품", "300만원 이상 상품", "100만원 미만 상품",
                "재편성", "유사신규 / 신규(타겟)", "신규",
            ]],
        ]
    return output, False


def _build_target_monthly_overview_table(
    target_sends: pd.DataFrame,
    target_products: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """선택 기간 내 월별·타겟별 주요 성과를 기간 전체 표와 같은 기준으로 집계합니다.

    월별 분자/분모를 별도로 합산하여 계산하며, 선택한 기간의 첫·마지막 달은
    선택일 내 발송만 포함합니다. 데이터가 있는 달만 순서대로 표시합니다.
    """
    columns = ["월", "지표", "전체", "3040 남성", "5060 남성", "3040 여성", "5060 여성"]
    if target_sends is None or target_sends.empty or "_date" not in target_sends.columns:
        return pd.DataFrame(columns=columns)

    send_month = pd.to_datetime(target_sends["_date"], errors="coerce").dt.to_period("M")
    if target_products is not None and not target_products.empty and "_date" in target_products.columns:
        product_month = pd.to_datetime(target_products["_date"], errors="coerce").dt.to_period("M")
    else:
        product_month = None

    months = sorted(send_month.dropna().unique())
    monthly_views = []
    for month in months:
        month_sends = target_sends.loc[send_month.eq(month)].copy()
        month_products = (
            target_products.loc[product_month.eq(month)].copy()
            if product_month is not None else None
        )
        # 기존 전체 기간 성과표와 계산식을 일치시킵니다.
        monthly, _ = _build_target_overview_table(month_sends, month_products)
        monthly.insert(0, "월", f"{month.year}년 {month.month:02d}월")
        monthly_views.append(monthly)

    return pd.concat(monthly_views, ignore_index=True)[columns] if monthly_views else pd.DataFrame(columns=columns)


def _build_target_weekly_overview_table(
    target_sends: pd.DataFrame, target_products: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """선택 기간의 날짜를 월요일 시작 7일 단위로 나눠 타겟 지표와 상품구성을 집계."""
    columns = ["주차", "지표", "전체", "3040 남성", "5060 남성", "3040 여성", "5060 여성"]
    if target_sends is None or target_sends.empty or "_date" not in target_sends.columns:
        return pd.DataFrame(columns=columns)

    send_dates = pd.to_datetime(target_sends["_date"], errors="coerce").dt.normalize()
    send_week = send_dates - pd.to_timedelta(send_dates.dt.weekday, unit="D")
    if isinstance(target_products, pd.DataFrame) and not target_products.empty and "_date" in target_products.columns:
        product_dates = pd.to_datetime(target_products["_date"], errors="coerce").dt.normalize()
        product_week = product_dates - pd.to_timedelta(product_dates.dt.weekday, unit="D")
    else:
        product_week = None

    records = []
    for week in sorted(send_week.dropna().unique()):
        start = pd.Timestamp(week)
        week_sends = target_sends.loc[send_week.eq(start)].copy()
        week_products = target_products.loc[product_week.eq(start)].copy() if product_week is not None else None
        table, _ = _build_target_overview_table(week_sends, week_products)
        table.insert(0, "주차", f"{start.year}년 {start.month:02d}{start.day:02d}주차")
        records.append(table)
    return pd.concat(records, ignore_index=True)[columns] if records else pd.DataFrame(columns=columns)


def _target_analysis_raw_fast(data: pd.DataFrame, group_keys: list[str]) -> pd.DataFrame:
    view = grouped_send_table(data, group_keys).copy()
    view = view.rename(columns={
        "CTR(uniq)": "CTR",
        "CVR(클릭>구매)": "CVR",
        "발송당매출(발송횟수)": "1회 주문금액",
    })
    if "SEG" in view.columns:
        view["SEG"] = view["SEG"].map(clean_identifier_value)
    if "객단가" not in view.columns:
        orders = pd.to_numeric(view.get("주문건수", 0), errors="coerce").fillna(0)
        amounts = pd.to_numeric(view.get("주문금액", 0), errors="coerce").fillna(0)
        view["객단가"] = amounts.div(orders.replace(0, pd.NA)).fillna(0)
    view = view.sort_values("SPM", ascending=False).reset_index(drop=True)
    view.insert(0, "순위", range(1, len(view) + 1))
    return view


def _format_target_view_fast(view: pd.DataFrame, group_keys: list[str]) -> pd.DataFrame:
    out = view.copy()
    column_order = ["순위"] + group_keys + [
        "발송횟수", "발송건수", "클릭수", "주문건수", "주문금액",
        "CTR", "CVR", "SPM", "객단가", "1회 주문금액",
    ]
    out = out[[c for c in column_order if c in out.columns]].copy()
    for col in ["발송횟수", "발송건수", "클릭수", "주문건수", "주문금액", "객단가", "1회 주문금액"]:
        if col in out.columns:
            out[col] = out[col].map(fmt_num)
    for col in ["CTR", "CVR"]:
        if col in out.columns:
            out[col] = out[col].map(fmt_pct)
    if "SPM" in out.columns:
        out["SPM"] = out["SPM"].map(lambda x: f"{float(x):.1f}")
    return out


def _build_target_menu_bundle(
    products: pd.DataFrame,
    sends: pd.DataFrame,
    target_start,
    target_end,
) -> dict:
    start_ts = pd.Timestamp(target_start).normalize()
    end_ts = pd.Timestamp(target_end).normalize()
    send_dates = pd.to_datetime(sends.get("_date"), errors="coerce").dt.normalize()
    product_dates = pd.to_datetime(products.get("_date"), errors="coerce").dt.normalize()
    target_sends = sends.loc[send_dates.between(start_ts, end_ts, inclusive="both")].copy()
    target_products = products.loc[product_dates.between(start_ts, end_ts, inclusive="both")].copy()

    if target_sends.empty:
        return {
            "target_sends": target_sends,
            "target_products": target_products,
            "gender_age_raw": pd.DataFrame(),
            "gender_age_seg_raw": pd.DataFrame(),
            "gender_age_view": pd.DataFrame(),
            "gender_age_seg_view": pd.DataFrame(),
            "overview_view": pd.DataFrame(),
            "overview_has_ad_info": False,
        }

    gender_age_raw = _target_analysis_raw_fast(target_sends, ["성별", "연령"])
    gender_age_seg_raw = _target_analysis_raw_fast(target_sends, ["성별", "연령", "SEG"])
    overview_view, overview_has_ad_info = _build_target_overview_table(target_sends, target_products)
    return {
        "target_sends": target_sends,
        "target_products": target_products,
        "gender_age_raw": gender_age_raw,
        "gender_age_seg_raw": gender_age_seg_raw,
        "gender_age_view": _format_target_view_fast(gender_age_raw, ["성별", "연령"]),
        "gender_age_seg_view": _format_target_view_fast(gender_age_seg_raw, ["성별", "연령", "SEG"]),
        "overview_view": overview_view,
        "overview_has_ad_info": overview_has_ad_info,
    }


def _build_target_history_view_fast(
    target_products: pd.DataFrame,
    target_sends: pd.DataFrame,
    selected_gender: str,
    selected_age: str,
    selected_seg: str,
) -> pd.DataFrame:
    history = target_products.copy()
    if "성별" in history.columns:
        history = history[history["성별"].fillna("").astype(str).str.strip().eq(selected_gender)]
    if "연령" in history.columns:
        history = history[history["연령"].map(clean_identifier_value).eq(selected_age)]
    if selected_seg and "SEG" in history.columns:
        history = history[history["SEG"].map(clean_identifier_value).eq(selected_seg)]
    if history.empty:
        return pd.DataFrame()

    send_count_col = first_col(target_sends, ["발송 성공 건수", "총 발송 건수"])

    send_lookup = target_sends.copy()
    send_lookup["_date_key"] = pd.to_datetime(send_lookup["_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    send_lookup["_time_key"] = (
        send_lookup["시간대"].map(_v4482_time_key)
        if "시간대" in send_lookup.columns else ""
    )
    send_lookup["_send_count"] = (
        pd.to_numeric(send_lookup[send_count_col], errors="coerce").fillna(0)
        if send_count_col else 0
    )
    send_time_map = send_lookup.groupby(["_date_key", "_time_key"])["_send_count"].sum().to_dict()

    history["발송일"] = pd.to_datetime(history["_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    history["_time_key"] = (
        history["시간대"].map(_v4482_time_key) if "시간대" in history.columns else ""
    )
    if "SEG" in history.columns:
        history["SEG"] = history["SEG"].map(clean_identifier_value)
    else:
        history["SEG"] = ""
    price_series = history["멤버십혜택가"] if "멤버십혜택가" in history.columns else pd.Series(0, index=history.index)
    history["행사가"] = pd.to_numeric(price_series, errors="coerce").fillna(0)
    history["_send_count"] = [
        send_time_map.get((date_key, time_key), 0)
        for date_key, time_key in zip(history["발송일"], history["_time_key"])
    ]
    amounts = pd.to_numeric(history.get("주문금액", 0), errors="coerce").fillna(0)
    send_counts = pd.to_numeric(history["_send_count"], errors="coerce").fillna(0)
    history["SPM"] = amounts.div(send_counts.replace(0, pd.NA)).fillna(0)
    normal_series = history["정상가"] if "정상가" in history.columns else pd.Series(0, index=history.index)
    history["할인율"] = [
        floor_discount_rate(normal, sale)
        for normal, sale in zip(normal_series, history["행사가"])
    ]

    history_cols = [
        "발송일", "SEG", "쇼라코드", "알파코드", "상품명",
        "정상가", "행사가", "할인율", "주문금액", "SPM",
    ]
    view = history[[c for c in history_cols if c in history.columns]].sort_values("발송일", ascending=False).copy()
    for col in ["정상가", "행사가", "주문금액"]:
        if col in view.columns:
            view[col] = view[col].map(format_integer_price)
    if "할인율" in view.columns:
        view["할인율"] = view["할인율"].map(
            lambda x: f"{float(x) * 100:.0f}%" if pd.notna(x) else "-"
        )
    if "SPM" in view.columns:
        view["SPM"] = view["SPM"].map(lambda x: f"{float(x):.1f}")
    return view




# 타겟별 성과: 실제 발송 상품 행 기준 판매금액 상위/하위 10개.
# 판매금액이 0원인 편성 상품은 제외해, 실제 판매 성과가 있는 상품 간 하위 순위를 보여줍니다.
def _build_target_product_sales_rankings(
    target_products: pd.DataFrame,
) -> dict[str, tuple[pd.DataFrame, pd.DataFrame]]:
    targets = ["전체", "3040 남성", "5060 남성", "3040 여성", "5060 여성"]
    columns = ["발송일", "상품명", "멤버십혜택가", "판매건수", "판매수량", "판매금액", "추가노출"]
    empty = pd.DataFrame(columns=columns)
    result = {name: (empty.copy(), empty.copy()) for name in targets}
    if target_products is None or target_products.empty or "_date" not in target_products.columns:
        return result

    work = target_products.copy()
    dates = pd.to_datetime(work["_date"], errors="coerce")
    work = work.loc[dates.notna()].copy()
    if work.empty:
        return result
    work["_rank_date"] = pd.to_datetime(work["_date"], errors="coerce")
    work["발송일"] = work["_rank_date"].dt.strftime("%Y.%m.%d")
    genders = work["성별"] if "성별" in work.columns else pd.Series("", index=work.index)
    ages = work["연령"] if "연령" in work.columns else pd.Series("", index=work.index)
    genders = genders.fillna("").astype(str).str.strip().replace({"남": "남성", "여": "여성"})
    ages = ages.map(clean_identifier_value)
    work["_rank_target"] = (ages + " " + genders).str.strip()

    # 판매금액뿐 아니라 판매건수/수량도 실제 상품 RAW 수치를 사용합니다.
    def source_numbers(column):
        if column not in work.columns:
            return pd.Series(0.0, index=work.index)
        raw = work[column].astype(str).str.replace(",", "", regex=False).str.replace("원", "", regex=False)
        return pd.to_numeric(raw, errors="coerce").fillna(0)

    work["_rank_amount"] = source_numbers("주문금액")
    work["_rank_orders"] = source_numbers("주문건수")
    work["_rank_units"] = source_numbers("주문수량")
    work["_rank_price"] = source_numbers("멤버십혜택가")
    # 예시처럼 판매금액이 발생한 편성 행을 대상으로 하위 10개를 산정합니다.
    work = work.loc[work["_rank_amount"].gt(0)].copy()

    def display(subset):
        if subset.empty:
            return empty.copy()
        exposure = subset["추가노출"] if "추가노출" in subset.columns else pd.Series("", index=subset.index)
        names = subset["상품명"] if "상품명" in subset.columns else pd.Series("", index=subset.index)
        out = pd.DataFrame({
            "발송일": subset["발송일"].astype(str),
            "상품명": names.fillna("").astype(str).str.strip(),
            "멤버십혜택가": subset["_rank_price"].map(lambda v: f"{int(round(v)):,}"),
            "판매건수": subset["_rank_orders"].map(lambda v: f"{int(round(v)):,}"),
            "판매수량": subset["_rank_units"].map(lambda v: f"{int(round(v)):,}"),
            "판매금액": subset["_rank_amount"].map(lambda v: f"{int(round(v)):,}"),
            "추가노출": exposure.fillna("").astype(str).str.strip().replace({"": "-", "nan": "-", "None": "-"}),
        }, index=subset.index)
        return out[columns].reset_index(drop=True)

    for target in targets:
        group = work if target == "전체" else work.loc[work["_rank_target"].eq(target)]
        if group.empty:
            continue
        # 동률이면 발송일 오름차순으로 정렬해 선택 순위를 재현 가능하게 합니다.
        top = group.sort_values(["_rank_amount", "_rank_date"], ascending=[False, True], kind="stable").head(10)
        bottom = group.sort_values(["_rank_amount", "_rank_date"], ascending=[True, True], kind="stable").head(10)
        result[target] = (display(top), display(bottom))
    return result


def _build_target_best_product_views(
    products: pd.DataFrame,
    start_date,
    end_date,
) -> dict[tuple[str, str], pd.DataFrame]:
    """선택 기간의 성별·연령별 상품 실적을 주문금액 높은 순으로 반환합니다."""
    target_groups = [
        ("전체", "전체"),
        ("남성", "3040"),
        ("남성", "5060"),
        ("여성", "3040"),
        ("여성", "5060"),
    ]
    result = {key: pd.DataFrame() for key in target_groups}
    if products is None or products.empty or "_date" not in products.columns:
        return result

    start_ts = pd.Timestamp(start_date).normalize()
    end_ts = pd.Timestamp(end_date).normalize()
    dates = pd.to_datetime(products["_date"], errors="coerce").dt.normalize()
    period = products.loc[dates.between(start_ts, end_ts, inclusive="both")].copy()
    if period.empty:
        return result

    period["_target_gender"] = (
        period["성별"].fillna("").astype(str).str.strip()
        if "성별" in period.columns else ""
    )
    period["_target_age"] = (
        period["연령"].map(clean_identifier_value)
        if "연령" in period.columns else ""
    )
    period["발송일"] = pd.to_datetime(period["_date"], errors="coerce").dt.strftime("%Y-%m-%d")

    display_cols = [
        "발송일", "알파코드", "쇼라코드", "상품명",
        "정상가", "멤버십혜택가", "할인율", "추가노출",
        "주문건수", "주문수량", "주문금액",
    ]

    for gender, age in target_groups:
        if gender == "전체":
            sub = period.copy()
        else:
            sub = period[
                period["_target_gender"].eq(gender)
                & period["_target_age"].eq(age)
            ].copy()
        if sub.empty:
            result[(gender, age)] = pd.DataFrame(columns=display_cols)
            continue

        # '베스트상품' 메뉴는 선택 기간 내 실제 발송 상품을 주문금액 높은 순으로 보여줍니다.
        sub["_order_amount_sort"] = pd.to_numeric(sub.get("주문금액", 0), errors="coerce").fillna(0)
        sub["_date_sort"] = pd.to_datetime(sub["_date"], errors="coerce")
        sub = sub.sort_values(
            ["_order_amount_sort", "_date_sort"],
            ascending=[False, False],
            kind="stable",
        )
        for col in display_cols:
            if col not in sub.columns:
                sub[col] = ""
        view = sub[display_cols].copy()

        for code_col in ["알파코드", "쇼라코드"]:
            if code_col in view.columns:
                view[code_col] = view[code_col].map(clean_identifier_value)
        if "할인율" in view.columns:
            view["할인율"] = view["할인율"].map(format_discount_percent)
        if "추가노출" in view.columns:
            view["추가노출"] = view["추가노출"].fillna("").astype(str).replace({"nan": "", "None": ""})
        for money_col in ["정상가", "멤버십혜택가", "주문금액"]:
            if money_col in view.columns:
                view[money_col] = view[money_col].map(format_integer_price)
        for count_col in ["주문건수", "주문수량"]:
            if count_col in view.columns:
                view[count_col] = view[count_col].map(
                    lambda value: format_integer_price(value)
                    if str(value).strip() not in ["", "nan", "None"] else ""
                )
        result[(gender, age)] = view.reset_index(drop=True)

    return result


def _build_target_best_integrated_views(
    products: pd.DataFrame,
    start_date,
    end_date,
) -> dict[tuple[str, str], pd.DataFrame]:
    """타겟별 상품을 알파코드·쇼라코드 기준으로 묶어 누적 성과를 반환합니다."""
    target_groups = [
        ("전체", "전체"),
        ("남성", "3040"),
        ("남성", "5060"),
        ("여성", "3040"),
        ("여성", "5060"),
    ]
    # 상품 기준 표: 선택 기간·타겟의 동일 알파코드/쇼라코드를 1개 상품으로 합산합니다.
    display_cols = [
        "발송횟수", "알파코드", "쇼라코드", "상품명", "멤버십혜택가",
        "주문건수", "주문수량", "주문금액", "1회 주문금액", "정상가", "할인율",
    ]
    result = {
        key: pd.DataFrame(columns=display_cols)
        for key in target_groups
    }
    if products is None or products.empty or "_date" not in products.columns:
        return result

    start_ts = pd.Timestamp(start_date).normalize()
    end_ts = pd.Timestamp(end_date).normalize()
    dates = pd.to_datetime(products["_date"], errors="coerce").dt.normalize()
    period = products.loc[dates.between(start_ts, end_ts, inclusive="both")].copy()
    if period.empty:
        return result

    period["_target_gender"] = (
        period["성별"].fillna("").astype(str).str.strip()
        if "성별" in period.columns else ""
    )
    period["_target_age"] = (
        period["연령"].map(clean_identifier_value)
        if "연령" in period.columns else ""
    )
    period["_alpha_code"] = (
        period["알파코드"].map(clean_identifier_value)
        if "알파코드" in period.columns
        else pd.Series("", index=period.index, dtype="object")
    )
    period["_shora_code"] = (
        period["쇼라코드"].map(clean_identifier_value)
        if "쇼라코드" in period.columns
        else pd.Series("", index=period.index, dtype="object")
    )
    period["_product_name"] = (
        period["상품명"].fillna("").astype(str).str.strip()
        if "상품명" in period.columns
        else pd.Series("", index=period.index, dtype="object")
    )
    period["_date_sort"] = pd.to_datetime(period["_date"], errors="coerce")
    period["_integrated_key"] = [
        f"A:{alpha}|S:{shora}" if alpha or shora else f"N:{name}"
        for alpha, shora, name in zip(
            period["_alpha_code"], period["_shora_code"], period["_product_name"]
        )
    ]

    def _first_nonblank(series: pd.Series):
        for value in series.tolist():
            if pd.notna(value) and str(value).strip() not in {"", "nan", "None"}:
                return value
        return ""

    def _latest_positive_number(group: pd.DataFrame, column: str) -> float:
        if column not in group.columns:
            return 0.0
        values = pd.to_numeric(
            group[column].astype(str).str.replace(",", "", regex=False),
            errors="coerce",
        )
        positive = values[values.gt(0)]
        return float(positive.iloc[0]) if not positive.empty else 0.0

    for gender, age in target_groups:
        if gender == "전체":
            sub = period.copy()
        else:
            sub = period[
                period["_target_gender"].eq(gender)
                & period["_target_age"].eq(age)
            ].copy()
        if sub.empty:
            continue

        sub = sub.sort_values("_date_sort", ascending=False, kind="stable")
        rows = []
        for _, group in sub.groupby("_integrated_key", sort=False, dropna=False):
            # 같은 날짜·시간이라도 MMS/RCS가 병행됐거나 타겟이 다른 경우에는
            # 각각의 실제 발송을 별도 회차로 계산합니다. 한 발송의 분할 상품행은 1회로 묶습니다.
            send_keys = _send_run_key_series(group).astype(str)
            send_keys = send_keys + "|" + _weekly_kpi_channel_series(group).astype(str)
            if "성별" in group.columns:
                send_keys = send_keys + "|" + group["성별"].fillna("").astype(str).str.strip()
            if "연령" in group.columns:
                send_keys = send_keys + "|" + group["연령"].map(clean_identifier_value)
            send_count = int(send_keys.nunique())
            order_amount = float(num(group["주문금액"]).sum()) if "주문금액" in group.columns else 0.0
            order_count = float(num(group["주문건수"]).sum()) if "주문건수" in group.columns else 0.0
            order_quantity = float(num(group["주문수량"]).sum()) if "주문수량" in group.columns else 0.0
            average_amount = order_amount / send_count if send_count else 0.0
            normal_price = _latest_positive_number(group, "정상가")
            benefit_price = _latest_positive_number(group, "멤버십혜택가")
            discount_rate = (
                floor_discount_rate(normal_price, benefit_price)
                if normal_price > 0 and benefit_price > 0 else pd.NA
            )
            if pd.isna(discount_rate) and "할인율" in group.columns:
                discount_display = format_discount_percent(_first_nonblank(group["할인율"]))
            else:
                discount_display = format_discount_percent(discount_rate)

            rows.append({
                "알파코드": clean_identifier_value(_first_nonblank(group["_alpha_code"])),
                "쇼라코드": clean_identifier_value(_first_nonblank(group["_shora_code"])),
                "상품명": str(_first_nonblank(group["_product_name"])),
                "정상가": format_integer_price(normal_price),
                "멤버십혜택가": format_integer_price(benefit_price),
                "할인율": discount_display,
                "발송횟수": format_integer_price(send_count),
                "주문건수": format_integer_price(order_count),
                "주문수량": format_integer_price(order_quantity),
                "주문금액": format_integer_price(order_amount),
                "1회 주문금액": format_integer_price(average_amount),
                "_order_amount_sort": order_amount,
            })

        view = pd.DataFrame(rows)
        if view.empty:
            result[(gender, age)] = pd.DataFrame(columns=display_cols)
        else:
            result[(gender, age)] = (
                view.sort_values("_order_amount_sort", ascending=False, kind="stable")
                [display_cols]
                .reset_index(drop=True)
            )

    return result


def _product_mix_product_keys(df: pd.DataFrame) -> pd.Series:
    """알파코드·쇼라코드 조합, 코드가 없으면 상품명으로 상품을 식별합니다."""
    if df is None or df.empty:
        return pd.Series(dtype="object")
    alpha = df.get("알파코드", pd.Series("", index=df.index)).map(clean_identifier_value)
    shora = df.get("쇼라코드", pd.Series("", index=df.index)).map(clean_identifier_value)
    names = df.get("상품명", pd.Series("", index=df.index)).fillna("").astype(str).str.strip()
    return pd.Series(
        [
            f"A:{a}|S:{s}" if a or s else (f"N:{name}" if name else "")
            for a, s, name in zip(alpha, shora, names)
        ],
        index=df.index,
        dtype="object",
    )


def _product_mix_top30_keys(products: pd.DataFrame) -> set[str]:
    """전체 데이터 기간 누적 주문금액 상위 30개 상품 키를 반환합니다."""
    if products is None or products.empty:
        return set()
    work = products.copy()
    work["_mix_product_key"] = _product_mix_product_keys(work)
    work["_mix_amount"] = pd.to_numeric(
        work.get("주문금액", pd.Series(0, index=work.index)), errors="coerce"
    ).fillna(0)
    work = work[work["_mix_product_key"].ne("")]
    if work.empty:
        return set()
    totals = work.groupby("_mix_product_key", as_index=True)["_mix_amount"].sum()
    return set(totals.nlargest(30).index.astype(str).tolist())


def _product_mix_period_metrics(
    product_rows: pd.DataFrame,
    send_rows: pd.DataFrame,
    top30_keys: set[str],
) -> dict:
    """한 월 또는 한 주차의 상품 구성·발송 효율 지표를 계산합니다."""
    product_rows = product_rows.copy() if isinstance(product_rows, pd.DataFrame) else pd.DataFrame()
    send_rows = send_rows.copy() if isinstance(send_rows, pd.DataFrame) else pd.DataFrame()
    total_products = int(len(product_rows))

    send_count_col = first_col(send_rows, ["발송 성공 건수", "총 발송 건수"]) if not send_rows.empty else None
    click_col = first_col(send_rows, ["클릭 수(uniq)", "클릭 수"]) if not send_rows.empty else None
    sent = (
        float(pd.to_numeric(send_rows[send_count_col], errors="coerce").fillna(0).sum())
        if send_count_col else 0.0
    )
    clicks = (
        float(pd.to_numeric(send_rows[click_col], errors="coerce").fillna(0).sum())
        if click_col else 0.0
    )
    send_amount = (
        float(pd.to_numeric(send_rows.get("주문금액", 0), errors="coerce").fillna(0).sum())
        if not send_rows.empty and "주문금액" in send_rows.columns else 0.0
    )
    product_amount = (
        float(pd.to_numeric(product_rows.get("주문금액", 0), errors="coerce").fillna(0).sum())
        if not product_rows.empty and "주문금액" in product_rows.columns else 0.0
    )
    order_amount = send_amount if not send_rows.empty and "주문금액" in send_rows.columns else product_amount
    # 1회 주문수량 = 선택 기간의 주문수량 합계 / 실제 발송횟수.
    # 발송 RAW에 주문수량 열은 있지만 값이 모두 0으로 채워진 경우(미수집/누락),
    # 상품 RAW에 유효한 수량이 있으면 그 합계를 사용합니다.
    # 두 RAW 모두 유효하면 운영실적과 동일한 발송 RAW를 우선합니다.
    send_quantity = (
        float(pd.to_numeric(send_rows["주문수량"], errors="coerce").fillna(0).sum())
        if not send_rows.empty and "주문수량" in send_rows.columns else None
    )
    product_quantity = (
        float(pd.to_numeric(product_rows["주문수량"], errors="coerce").fillna(0).sum())
        if not product_rows.empty and "주문수량" in product_rows.columns else None
    )
    if send_quantity is not None and (send_quantity != 0 or not product_quantity):
        order_quantity = send_quantity
    else:
        order_quantity = product_quantity

    # 월별 비교의 발송횟수는 날짜·시간대·유형(MMS/RCS)을 함께 보아 중복을 방지합니다.
    # MMS와 RCS가 같은 날짜·시간대에 존재해도 서로 다른 발송으로 집계합니다.
    if not send_rows.empty:
        send_keys = _send_run_key_series(send_rows).astype(str)
        send_channels = _weekly_kpi_channel_series(send_rows).reindex(send_rows.index).fillna("MMS")
        send_count = int((send_keys + "|" + send_channels.astype(str)).nunique())
    else:
        send_count = _unique_send_count(product_rows)

    # CTR과 클릭수 모두 Uniq 기준, CVR은 유니크 클릭수 대비 주문건수입니다.
    if not send_rows.empty and "주문건수" in send_rows.columns:
        order_count = float(pd.to_numeric(send_rows["주문건수"], errors="coerce").fillna(0).sum())
    elif not product_rows.empty and "주문건수" in product_rows.columns:
        order_count = float(pd.to_numeric(product_rows["주문건수"], errors="coerce").fillna(0).sum())
    else:
        order_count = 0.0

    counts = {
        "재편성": 0,
        "유사신규": 0,
        "신규": 0,
        "300만원 이상 상품": 0,
        "100만원 미만 상품": 0,
        "최저가 미확보 상품": 0,
        "TOP30 상품 포함": 0,
    }
    if not product_rows.empty:
        operation_labels = _weekly_normalize_operation_labels(product_rows)
        if operation_labels is not None:
            operation_labels = operation_labels.reindex(product_rows.index).fillna("").astype(str).str.strip()
            rerun_mask = operation_labels.str.contains("재편성", na=False)
            similar_mask = _operation_similar_target_mask(operation_labels) & ~rerun_mask
            new_mask = operation_labels.str.contains("신규", na=False) & ~similar_mask & ~rerun_mask
            counts["재편성"] = int(rerun_mask.sum())
            counts["유사신규"] = int(similar_mask.sum())
            counts["신규"] = int(new_mask.sum())

        amounts = pd.to_numeric(
            product_rows.get("주문금액", pd.Series(0, index=product_rows.index)),
            errors="coerce",
        ).fillna(0)
        counts["300만원 이상 상품"] = int(amounts.ge(3_000_000).sum())
        counts["100만원 미만 상품"] = int(amounts.lt(1_000_000).sum())

        lowest = pd.to_numeric(
            product_rows.get("발송일 최저가", pd.Series(pd.NA, index=product_rows.index)),
            errors="coerce",
        )
        benefit = pd.to_numeric(
            product_rows.get("멤버십혜택가", pd.Series(pd.NA, index=product_rows.index)),
            errors="coerce",
        )
        if lowest.notna().any() and benefit.notna().any():
            counts["최저가 미확보 상품"] = int((lowest.gt(0) & benefit.gt(lowest)).sum())
        else:
            status_col = first_col(product_rows, ["최저가 확보", "최저가 여부"])
            if status_col:
                status = product_rows[status_col].fillna("").astype(str).str.strip()
                counts["최저가 미확보 상품"] = int(
                    (status.eq("X") | status.str.contains("미확보", na=False)).sum()
                )

        product_keys = _product_mix_product_keys(product_rows)
        counts["TOP30 상품 포함"] = int(product_keys.isin(top30_keys).sum())

    result = {
        "발송횟수": send_count,
        "발송건수": sent,
        "클릭수": clicks,
        "주문건수": order_count,
        "주문금액": order_amount,
        "주문수량": order_quantity if order_quantity is not None else pd.NA,
        # 1회 지표는 월/주차별 주문 실적 합계를 같은 구간의 실제 발송횟수로 나눕니다.
        "1회 주문금액": (order_amount / send_count) if send_count > 0 else pd.NA,
        "1회 주문건수": (order_count / send_count) if send_count > 0 else pd.NA,
        "1회 주문수량": (order_quantity / send_count) if send_count > 0 and order_quantity is not None else pd.NA,
        "CTR": (clicks / sent * 100) if sent > 0 else pd.NA,
        "CVR": (order_count / clicks * 100) if clicks > 0 else pd.NA,
        "SPM": (order_amount / sent) if sent > 0 else pd.NA,
        "객단가": (order_amount / order_count) if order_count > 0 else pd.NA,
        "전체 상품수": total_products,
    }
    for label, count in counts.items():
        result[f"{label}_개수"] = int(count)
        result[f"{label}_비중"] = (count / total_products * 100) if total_products else pd.NA
    return result


def _build_product_mix_comparison(
    products: pd.DataFrame,
    sends: pd.DataFrame,
    selected_month: str | None = None,
    send_type: str = "전체",
) -> dict:
    """선택한 발송유형의 월별 비교 및 선택 월 주차별 비교를 생성합니다."""
    product_data = products.copy() if isinstance(products, pd.DataFrame) else pd.DataFrame()
    send_data = sends.copy() if isinstance(sends, pd.DataFrame) else pd.DataFrame()
    empty = {
        "months": [], "selected_month": "", "monthly": pd.DataFrame(),
        "weeks": [], "weekly": pd.DataFrame(),
    }
    if product_data.empty or "_date" not in product_data.columns:
        return empty

    # 상품 RAW는 유형 열 우선, 미표기 시 발송 RAW의 날짜/시간/소재로 확인합니다.
    # 발송 RAW는 '유형' 열까지 확인해 MMS/RCS를 구분합니다.
    # 전체에서는 기존 결과가 정확히 유지되도록 필터를 적용하지 않습니다.
    if send_type in {"MMS", "RCS"}:
        product_channels = _monthly_product_channels(product_data, send_data)
        product_data = product_data.loc[product_channels.eq(send_type)].copy()
        if not send_data.empty:
            send_channels = _weekly_kpi_channel_series(send_data)
            send_data = send_data.loc[send_channels.eq(send_type)].copy()
        if product_data.empty:
            return empty

    # '전체' 보기에서는 월·주차를 MMS/RCS 두 열로 나누기 위해 미리 채널을 확인합니다.
    # 상품 RAW의 유형을 우선하고, 유형이 없으면 발송 RAW와 매칭한 기존 판별식을 사용합니다.
    if send_type == "전체":
        product_data["_mix_channel"] = _monthly_product_channels(product_data, send_data)
        if not send_data.empty:
            send_data["_mix_channel"] = _weekly_kpi_channel_series(send_data)

    product_data["_mix_date"] = pd.to_datetime(product_data["_date"], errors="coerce").dt.normalize()
    product_data = product_data[product_data["_mix_date"].notna()].copy()
    if product_data.empty:
        return empty
    product_data["_mix_month"] = product_data["_mix_date"].dt.strftime("%Y-%m")
    product_data["_mix_year"] = product_data["_mix_date"].dt.year.astype(int)

    if not send_data.empty and "_date" in send_data.columns:
        send_data["_mix_date"] = pd.to_datetime(send_data["_date"], errors="coerce").dt.normalize()
        send_data = send_data[send_data["_mix_date"].notna()].copy()
        send_data["_mix_month"] = send_data["_mix_date"].dt.strftime("%Y-%m")
    else:
        send_data = pd.DataFrame()

    months = sorted(product_data["_mix_month"].dropna().astype(str).unique().tolist())
    if not months:
        return empty
    selected_month = str(selected_month or "").strip()
    if selected_month not in months:
        selected_month = months[-1]

    top30_keys = _product_mix_top30_keys(product_data)
    multiple_years = len({month[:4] for month in months}) > 1
    monthly_rows = []
    for month in months:
        month_products = product_data[product_data["_mix_month"].eq(month)].copy()
        month_sends = (
            send_data[send_data["_mix_month"].eq(month)].copy()
            if not send_data.empty else pd.DataFrame()
        )
        metrics = _product_mix_period_metrics(month_products, month_sends, top30_keys)
        if send_type == "전체":
            for channel in ("MMS", "RCS"):
                channel_products = month_products.loc[month_products["_mix_channel"].eq(channel)]
                channel_sends = (
                    month_sends.loc[month_sends["_mix_channel"].eq(channel)]
                    if "_mix_channel" in month_sends.columns else pd.DataFrame()
                )
                channel_metrics = _product_mix_period_metrics(channel_products, channel_sends, top30_keys)
                metrics.update({f"{channel}_{name}": value for name, value in channel_metrics.items()})
        year_text, month_text = month.split("-")
        metrics["구간"] = month
        metrics["표시명"] = (
            f"{year_text[2:]}년 {int(month_text):02d}월" if multiple_years else f"{int(month_text):02d}월"
        )
        monthly_rows.append(metrics)

    selected_products = product_data[product_data["_mix_month"].eq(selected_month)].copy()
    weekly_rows = []
    selected_week_labels = (
        selected_products["주차"].fillna("").astype(str).str.strip()
        if "주차" in selected_products.columns
        else pd.Series("", index=selected_products.index, dtype="object")
    )
    if selected_week_labels.ne("").any():
        selected_products["_mix_week"] = selected_week_labels
        selected_products = selected_products[selected_products["_mix_week"].ne("")]
        week_order = (
            selected_products.groupby(["_mix_year", "_mix_week"], as_index=False)["_mix_date"]
            .min().sort_values("_mix_date", kind="stable")
        )
        for _, week_info in week_order.iterrows():
            year = int(week_info["_mix_year"])
            week = str(week_info["_mix_week"])
            week_products = product_data[
                product_data["_mix_year"].eq(year)
                & product_data.get("주차", pd.Series("", index=product_data.index)).fillna("").astype(str).str.strip().eq(week)
            ].copy()
            week_start, week_end = _weekly_period_bounds(year, week, week_products)
            if not send_data.empty and pd.notna(week_start) and pd.notna(week_end):
                week_sends = send_data[
                    send_data["_mix_date"].between(week_start, week_end, inclusive="both")
                ].copy()
            else:
                week_sends = pd.DataFrame()
            metrics = _product_mix_period_metrics(week_products, week_sends, top30_keys)
            if send_type == "전체":
                for channel in ("MMS", "RCS"):
                    channel_products = week_products.loc[week_products["_mix_channel"].eq(channel)]
                    channel_sends = (
                        week_sends.loc[week_sends["_mix_channel"].eq(channel)]
                        if "_mix_channel" in week_sends.columns else pd.DataFrame()
                    )
                    channel_metrics = _product_mix_period_metrics(channel_products, channel_sends, top30_keys)
                    metrics.update({f"{channel}_{name}": value for name, value in channel_metrics.items()})
            metrics["구간"] = f"{year}-{week}"
            metrics["표시명"] = week
            weekly_rows.append(metrics)
    else:
        selected_products["_mix_week_start"] = (
            selected_products["_mix_date"]
            - pd.to_timedelta(selected_products["_mix_date"].dt.weekday, unit="D")
        )
        for week_start in sorted(selected_products["_mix_week_start"].dropna().unique()):
            week_start = pd.Timestamp(week_start).normalize()
            week_end = week_start + pd.Timedelta(days=6)
            week_products = product_data[
                product_data["_mix_date"].between(week_start, week_end, inclusive="both")
            ].copy()
            week_sends = (
                send_data[send_data["_mix_date"].between(week_start, week_end, inclusive="both")].copy()
                if not send_data.empty else pd.DataFrame()
            )
            metrics = _product_mix_period_metrics(week_products, week_sends, top30_keys)
            if send_type == "전체":
                for channel in ("MMS", "RCS"):
                    channel_products = week_products.loc[week_products["_mix_channel"].eq(channel)]
                    channel_sends = (
                        week_sends.loc[week_sends["_mix_channel"].eq(channel)]
                        if "_mix_channel" in week_sends.columns else pd.DataFrame()
                    )
                    channel_metrics = _product_mix_period_metrics(channel_products, channel_sends, top30_keys)
                    metrics.update({f"{channel}_{name}": value for name, value in channel_metrics.items()})
            metrics["구간"] = week_start.strftime("%Y-%m-%d")
            metrics["표시명"] = week_start.strftime("%m%d주차")
            weekly_rows.append(metrics)

    monthly = pd.DataFrame(monthly_rows)
    weekly = pd.DataFrame(weekly_rows)
    return {
        "months": months,
        "selected_month": selected_month,
        "monthly": monthly,
        "weeks": weekly.get("구간", pd.Series(dtype="object")).astype(str).tolist(),
        "weekly": weekly,
    }


# 성과 비교 분석: 상품 편성/타겟 성과 공통 17개 지표를 한 행에 배치합니다.
_COMPARE17_BASE_METRICS = [
    "발송횟수", "주문금액", "주문건수", "1회 주문금액", "1회 주문건수",
    "발송건수", "클릭수", "CTR", "CVR", "SPM", "객단가",
]
_COMPARE17_COMPOSITION = [
    "최저가 미확보 상품", "300만원 이상 상품", "100만원 미만 상품",
    "재편성", "유사신규 / 신규(타겟)", "신규",
]
_COMPARE17_TARGETS = ["전체", "3040 남성", "5060 남성", "3040 여성", "5060 여성"]


def _comparison17_period_keys(data: pd.DataFrame, unit: str) -> pd.Series:
    """선택 기간 전체/달력 월/월요일 시작 주차 기준의 비교 키."""
    if data is None or data.empty or "_date" not in data.columns:
        return pd.Series(dtype="object", index=data.index if isinstance(data, pd.DataFrame) else None)
    dates = pd.to_datetime(data["_date"], errors="coerce").dt.normalize()
    if unit == "기간 전체":
        return pd.Series("all", index=data.index, dtype="object").where(dates.notna(), "")
    if unit == "월별":
        return dates.dt.strftime("%Y-%m").fillna("")
    starts = dates - pd.to_timedelta(dates.dt.weekday, unit="D")
    return starts.dt.strftime("%Y-%m-%d").fillna("")


def _comparison17_target_labels(data: pd.DataFrame) -> pd.Series:
    if data is None or data.empty:
        return pd.Series(dtype="object", index=data.index if isinstance(data, pd.DataFrame) else None)
    gender = data.get("성별", pd.Series("", index=data.index)).fillna("").astype(str).str.strip()
    gender = gender.replace({"남": "남성", "여": "여성"})
    age = data.get("연령", pd.Series("", index=data.index)).map(clean_identifier_value)
    return (age + " " + gender).str.strip()


def _comparison17_display_value(metric: str, values: dict) -> str:
    """기존 상품 구성 공용 계산식의 비율을 재계산하지 않고 표시만 정리합니다."""
    source = "유사신규" if metric == "유사신규 / 신규(타겟)" else metric
    if metric in _COMPARE17_COMPOSITION:
        total = int(values.get("전체 상품수", 0))
        if not total:
            return "—"  # 상품 원본이 없으면 0%라고 단정하지 않습니다.
        count = int(values.get(f"{source}_개수", 0))
        share = values.get(f"{source}_비중", pd.NA)
        return f"{count:,}개 ({float(share):.1f}%)" if pd.notna(share) else f"{count:,}개 (—)"
    number = values.get(metric, pd.NA)
    if number is None or pd.isna(number):
        return "—"
    number = float(number)
    if metric in {"CTR", "CVR"}:
        return f"{number:.1f}%"
    if metric == "SPM":
        return f"{number:,.1f}원"
    if metric in {"주문금액", "1회 주문금액", "객단가"}:
        return f"{number:,.0f}원"
    if metric in {"발송횟수", "클릭수"}:
        return f"{number:,.0f}회"
    return f"{number:,.0f}건"


def _build_comparison17_table(
    products_source: pd.DataFrame, sends_source: pd.DataFrame,
    start, end, channel: str, unit: str, analysis: str,
) -> pd.DataFrame:
    """조회 단위×분석 기준별 11개 실적+6개 편성 지표를 한 표로 생성.

    기존 상품구성비교의 _product_mix_period_metrics를 공통으로 사용하므로
    MMS/RCS 병행 회차, CTR/CVR/SPM 및 신규(타겟) 분류 기준이 일관됩니다.
    """
    start_ts, end_ts = pd.Timestamp(start).normalize(), pd.Timestamp(end).normalize()
    work = []
    for src in (products_source, sends_source):
        data = src.copy() if isinstance(src, pd.DataFrame) else pd.DataFrame()
        if data.empty or "_date" not in data.columns:
            work.append(data.iloc[0:0].copy())
            continue
        dates = pd.to_datetime(data["_date"], errors="coerce").dt.normalize()
        work.append(data.loc[dates.between(start_ts, end_ts, inclusive="both")].copy())
    product_data, send_data = work

    if channel in {"MMS", "RCS"}:
        # 상품 시트에 채널이 없으면 기존 월간 판별 로직으로 발송 RAW와 매칭합니다.
        if not product_data.empty:
            product_channel = _monthly_product_channels(product_data, send_data)
            product_data = product_data.loc[product_channel.eq(channel)].copy()
        if not send_data.empty:
            send_channel = _weekly_kpi_channel_series(send_data)
            send_data = send_data.loc[send_channel.eq(channel)].copy()

    for data in (product_data, send_data):
        data["_compare17_period"] = _comparison17_period_keys(data, unit)
        if analysis == "타겟 성과 분석":
            data["_compare17_target"] = _comparison17_target_labels(data)

    all_periods = sorted(set(product_data.get("_compare17_period", pd.Series(dtype="object")))
                         | set(send_data.get("_compare17_period", pd.Series(dtype="object"))))
    all_periods = [x for x in all_periods if x]
    rows = []
    for period in all_periods:
        period_products = product_data.loc[product_data["_compare17_period"].eq(period)]
        period_sends = send_data.loc[send_data["_compare17_period"].eq(period)]
        if unit == "기간 전체":
            period_label = "기간 전체"
        elif unit == "월별":
            year, month = period.split("-")
            period_label = f"{year}년 {month}월"
        else:
            week_start = pd.Timestamp(period)
            period_label = f"{week_start.year}년 {week_start.month:02d}월 {week_start.day:02d}일 주차"
        target_names = _COMPARE17_TARGETS if analysis == "타겟 성과 분석" else [None]
        for target in target_names:
            if target is None or target == "전체":
                filtered_products, filtered_sends = period_products, period_sends
            else:
                filtered_products = period_products.loc[period_products["_compare17_target"].eq(target)]
                filtered_sends = period_sends.loc[period_sends["_compare17_target"].eq(target)]
            metrics = _product_mix_period_metrics(filtered_products, filtered_sends, set())
            row = {"기간": period_label}
            if target is not None:
                row["타겟"] = target
            for metric in _COMPARE17_BASE_METRICS + _COMPARE17_COMPOSITION:
                row[metric] = _comparison17_display_value(metric, metrics)
            rows.append(row)
    columns = ["기간"] + (["타겟"] if analysis == "타겟 성과 분석" else []) + _COMPARE17_BASE_METRICS + _COMPARE17_COMPOSITION
    return pd.DataFrame(rows, columns=columns)


def _comparison17_html(view: pd.DataFrame) -> str:
    """17개 실적 컬럼을 한 표에 표시하고 기간·타겟 열을 가로스크롤에서 고정."""
    if view is None or view.empty:
        return '<div style="padding:18px;">선택 조건에 해당하는 데이터가 없습니다.</div>'
    has_target = "타겟" in view.columns
    header = "".join(
        '<th class="compare17-category' + (' compare17-category-start' if name == _COMPARE17_COMPOSITION[0] else '') + '">' + _html.escape(str(name)) + '</th>'
        if name in _COMPARE17_COMPOSITION else
        '<th>' + _html.escape(str(name)) + '</th>'
        for name in view.columns
    )
    previous = None
    body = []
    for _, row in view.iterrows():
        current = row["기간"]
        new_period = current != previous
        previous = current
        cells = []
        for name in view.columns:
            value = str(row[name])
            classes = []
            if name in {"기간", "타겟"}:
                classes.append("compare17-sticky")
            if name in _COMPARE17_COMPOSITION:
                classes.append("compare17-category")
                if name == _COMPARE17_COMPOSITION[0]:
                    classes.append("compare17-category-start")
            class_text = (' class="' + ' '.join(classes) + '"') if classes else ''
            cells.append(f'<td{class_text}>{_html.escape(value)}</td>')
        body.append(f'<tr{" class=compare17-period-start" if new_period else ""}>' + ''.join(cells) + '</tr>')
    return ("""<style>
      .compare17-scroll {overflow:auto;max-height:660px;width:100%;border:1px solid #e4e8ef;border-radius:12px;background:#fff;}
      .compare17-table {border-collapse:separate;border-spacing:0;font-size:12px;line-height:1.5;white-space:nowrap;width:max-content;min-width:100%;}
      .compare17-table th,.compare17-table td {box-sizing:border-box;border-right:1px solid #edf0f5;border-bottom:1px solid #edf0f5;padding:10px 13px;text-align:right;font-variant-numeric:tabular-nums;}
      .compare17-table th {position:sticky;top:0;z-index:3;background:#edf3fc;color:#334155;font-weight:800;text-align:center;}
      .compare17-table td {color:#253145;}
      .compare17-table tr.compare17-period-start td {border-top:2px solid #dce5f4;}
      .compare17-table td:first-child,.compare17-table th:first-child {position:sticky;left:0;min-width:175px;width:175px;max-width:175px;text-align:left;background:#f7faff;z-index:2;font-weight:700;}
      .compare17-table th:first-child {z-index:5;background:#e9f0fc;}
      .compare17-table:has(th:nth-child(19)) td:nth-child(2),
      .compare17-table:has(th:nth-child(19)) th:nth-child(2) {position:sticky;left:175px;min-width:110px;text-align:left;background:#f7faff;z-index:2;font-weight:700;}
      .compare17-table:has(th:nth-child(19)) th:nth-child(2) {z-index:5;background:#e9f0fc;}
      .compare17-table .compare17-category {background:#f5f8ff;}
      .compare17-table th.compare17-category {background:#e7efff;color:#204b9f;}
      .compare17-table tr:hover td:not(.compare17-sticky) {background:#f6f9ff;}
      .compare17-table .compare17-category-start {border-left:2px solid #b4cdfb;}
    </style><div class="compare17-scroll"><table class="compare17-table"><thead><tr>""" + header +
        '</tr></thead><tbody>' + ''.join(body) + '</tbody></table></div>')


def _product_mix_comparison_html(
    summary: pd.DataFrame,
    column_keys: list[str],
    selected_key: str = "",
    clickable_months: bool = False,
    send_type: str = "전체",
    monthly_view: bool = False,
    date_start: str = "",
    date_end: str = "",
    display_mode: str = "구분",
) -> str:
    """월별·주차별 지표 표. 전체의 표시 방식에 따라 MMS/RCS 구분 또는 합산합니다."""
    if summary is None or summary.empty or not column_keys:
        return '<div class="product-mix-empty">비교 데이터가 없습니다.</div>'
    lookup = summary.set_index("구간").to_dict("index")

    def _number(value, kind: str) -> str:
        try:
            if pd.isna(value):
                return "-"
            numeric = float(value)
        except Exception:
            return "-"
        if kind == "ctr":
            return f"{numeric:.1f}%"
        if kind == "spm":
            return f"{numeric:.1f}"
        if kind == "send":
            return f"{numeric:,.0f}건"
        if kind == "count":
            return f"{numeric:,.0f}회"
        if kind == "money":
            return f"{numeric:,.0f}원"
        if kind == "quantity":
            return f"{numeric:,.1f}개"
        if kind == "per_send_orders":
            return f"{numeric:,.0f}건"
        return f"{numeric:,.0f}"

    if monthly_view:
        metric_rows = [
            ("발송횟수", "발송횟수", "count"),
            ("주문금액", "주문금액", "money"),
            ("주문건수", "주문건수", "send"),
            ("1회 주문금액", "1회 주문금액", "money"),
            ("1회 주문건수", "1회 주문건수", "per_send_orders"),
            ("발송건수", "발송건수", "send"),
            ("클릭수", "클릭수", "send"),
            ("CTR", "CTR", "ctr"),
            ("CVR", "CVR", "ctr"),
            ("SPM", "SPM", "spm"),
            ("객단가", "객단가", "money"),
            ("최저가 미확보 상품", "최저가 미확보 상품", "count_share"),
            ("300만원 이상 상품", "300만원 이상 상품", "count_share"),
            ("100만원 미만 상품", "100만원 미만 상품", "count_share"),
            ("재편성", "재편성", "count_share"),
            ("유사신규 / 신규(타겟)", "유사신규", "count_share"),
            ("신규", "신규", "count_share"),
        ]
    else:
        # 주차별 비교도 월별과 동일한 지표·순서·원 단위를 사용합니다.
        metric_rows = [
            ("발송횟수", "발송횟수", "count"),
            ("주문금액", "주문금액", "money"),
            ("주문건수", "주문건수", "send"),
            ("1회 주문금액", "1회 주문금액", "money"),
            ("1회 주문건수", "1회 주문건수", "per_send_orders"),
            ("발송건수", "발송건수", "send"),
            ("클릭수", "클릭수", "send"),
            ("CTR", "CTR", "ctr"),
            ("CVR", "CVR", "ctr"),
            ("SPM", "SPM", "spm"),
            ("객단가", "객단가", "money"),
            ("최저가 미확보 상품", "최저가 미확보 상품", "count_share"),
            ("300만원 이상 상품", "300만원 이상 상품", "count_share"),
            ("100만원 미만 상품", "100만원 미만 상품", "count_share"),
            ("재편성", "재편성", "count_share"),
            ("유사신규 / 신규(타겟)", "유사신규", "count_share"),
            ("신규", "신규", "count_share"),
        ]

    split_channels = send_type == "전체" and display_mode != "합산"
    header_cells = []
    channel_header_cells = []
    for key in column_keys:
        item = lookup.get(key, {})
        label = _html.escape(str(item.get("표시명", key)))
        selected_class = " selected" if key == selected_key else ""
        if clickable_months:
            safe_key = _html.escape(str(key), quote=True)
            safe_type = _html.escape(str(send_type), quote=True)
            safe_view = "combined" if display_mode == "합산" else "split"
            # 월 제목을 클릭해도 발송 유형·표시 방식·조회 기간이 함께 유지됩니다.
            date_params = (
                f"&amp;mix_start={_html.escape(str(date_start), quote=True)}"
                f"&amp;mix_end={_html.escape(str(date_end), quote=True)}"
                if date_start and date_end else ""
            )
            content = (
                f'<a href="?menu=product-mix&amp;mix_month={safe_key}&amp;mix_type={safe_type}&amp;mix_view={safe_view}{date_params}" '
                f'target="_self">{label}</a>'
            )
        else:
            content = label
        colspan = ' colspan="2"' if split_channels else ''
        header_cells.append(f'<th class="period-col{selected_class}"{colspan}>{content}</th>')
        if split_channels:
            for channel in ("MMS", "RCS"):
                channel_header_cells.append(
                    f'<th class="period-col product-mix-channel-head{selected_class}">{channel}</th>'
                )

    body_rows = []
    for label, column, kind in metric_rows:
        cells = []
        for key in column_keys:
            item = lookup.get(key, {})
            selected_class = " selected" if key == selected_key else ""
            channels = ("MMS", "RCS") if split_channels else (None,)
            for channel in channels:
                # 전체 선택에서는 채널별 원시 수치로 별도 집계한 값만 사용합니다.
                value_col = f"{channel}_{column}" if channel else column
                if kind == "count_share":
                    count = int(float(item.get(f"{value_col}_개수", 0) or 0))
                    share = item.get(f"{value_col}_비중", pd.NA)
                    share_text = "-" if pd.isna(share) else f"{float(share):.1f}%"
                    value = f'{count:,}개 <span class="share">({share_text})</span>'
                else:
                    value = _number(item.get(value_col, pd.NA), kind)
                cells.append(f'<td class="period-col{selected_class}">{value}</td>')
        body_rows.append(
            f'<tr><th class="metric-name">{_html.escape(label)}</th>{"".join(cells)}</tr>'
        )

    min_width = max(760, 205 + len(column_keys) * (255 if split_channels else 132))
    first_col_rowspan = ' rowspan="2"' if split_channels else ''
    return (
        '<style>'
        '.product-mix-wrap{width:100%;overflow-x:auto;border:1px solid #dfe4ec;border-radius:11px;'
        'background:#fff;box-shadow:0 2px 8px rgba(25,42,70,.035);margin:2px 0 12px}'
        f'.product-mix-table{{width:100%;border-collapse:separate;border-spacing:0;min-width:{min_width}px;'
        'table-layout:fixed;font-size:13px;color:#111827}'
        '.product-mix-table th,.product-mix-table td{padding:9px 10px;text-align:center;'
        'border-right:1px solid #e7eaf0;border-bottom:1px solid #e7eaf0;white-space:nowrap}'
        '.product-mix-table thead th{background:#eef2f7;color:#334155;font-weight:900}'
        '.product-mix-table thead a{color:#334155;text-decoration:underline;text-underline-offset:3px;cursor:pointer}'
        '.product-mix-table .product-mix-channel-head{font-size:12px;background:#f8fafc;color:#475569;padding:7px 10px}'
        '.product-mix-table .metric-name{position:sticky;left:0;z-index:2;background:#f8fafc;'
        'text-align:left;font-weight:850;width:205px}'
        '.product-mix-table thead .metric-name{z-index:3;background:#eef2f7}'
        '.product-mix-table .period-col.selected{background:#f1edff;font-weight:900;color:#4b31c2}'
        '.product-mix-table thead .period-col.selected a{color:#4b31c2}'
        '.product-mix-table .share{font-size:11px;color:#64748b;font-weight:700}'
        '.product-mix-table tr:last-child th,.product-mix-table tr:last-child td{border-bottom:0}'
        '.product-mix-table th:last-child,.product-mix-table td:last-child{border-right:0}'
        '.product-mix-empty{padding:13px;border:1px solid #e5e7eb;border-radius:10px;background:#fff;color:#64748b}'
        '</style>'
        '<div class="product-mix-wrap"><table class="product-mix-table">'
        f'<thead><tr><th class="metric-name"{first_col_rowspan}>{"구분" if monthly_view else "주차"}</th>{"".join(header_cells)}</tr>'
        f'{"<tr>" + "".join(channel_header_cells) + "</tr>" if split_channels else ""}</thead>'
        f'<tbody>{"".join(body_rows)}</tbody></table></div>'
    )


# ─────────────────────────────────────────────────────────────────────────────
# 실적 요인 분석
# ─────────────────────────────────────────────────────────────────────────────
def _factor_period_catalog(products: pd.DataFrame, unit: str) -> list[dict]:
    """상품 데이터에 존재하는 주간·월간 기간을 오래된 순서로 반환합니다."""
    if products is None or products.empty or "_date" not in products.columns:
        return []
    d = products.copy()
    d["_fa_date"] = pd.to_datetime(d["_date"], errors="coerce").dt.normalize()
    d = d[d["_fa_date"].notna()].copy()
    if d.empty:
        return []

    if unit == "월간":
        month_values = sorted(d["_fa_date"].dt.strftime("%Y-%m").unique().tolist())
        result = []
        for month in month_values:
            start = pd.Timestamp(f"{month}-01")
            end = start + pd.offsets.MonthEnd(1)
            result.append({
                "key": f"M|{month}",
                "label": f"{start.year}년 {start.month:02d}월",
                "start": start.normalize(),
                "end": pd.Timestamp(end).normalize(),
                "year": int(start.year),
                "period": month,
            })
        return result

    if "주차" in d.columns and d["주차"].fillna("").astype(str).str.strip().ne("").any():
        d["_fa_week"] = d["주차"].fillna("").astype(str).str.strip()
        d["_fa_year"] = d["_fa_date"].dt.year.astype(int)
        order = (
            d[d["_fa_week"].ne("")]
            .groupby(["_fa_year", "_fa_week"], as_index=False)["_fa_date"].min()
            .sort_values("_fa_date", kind="stable")
        )
        result = []
        for _, row in order.iterrows():
            year, week = int(row["_fa_year"]), str(row["_fa_week"])
            week_products = d[d["_fa_year"].eq(year) & d["_fa_week"].eq(week)]
            start, end = _weekly_period_bounds(year, week, week_products)
            if pd.isna(start) or pd.isna(end):
                start = pd.Timestamp(row["_fa_date"]).normalize()
                end = start + pd.Timedelta(days=6)
            result.append({
                "key": f"W|{year}|{week}",
                "label": f"{year}년 · {week}",
                "start": pd.Timestamp(start).normalize(),
                "end": pd.Timestamp(end).normalize(),
                "year": year,
                "period": week,
            })
        return result

    starts = sorted(
        (d["_fa_date"] - pd.to_timedelta(d["_fa_date"].dt.weekday, unit="D"))
        .dropna().unique()
    )
    return [
        {
            "key": f"W|{pd.Timestamp(start).strftime('%Y-%m-%d')}",
            "label": f"{pd.Timestamp(start).year}년 · {pd.Timestamp(start).strftime('%m%d')}주차",
            "start": pd.Timestamp(start).normalize(),
            "end": pd.Timestamp(start).normalize() + pd.Timedelta(days=6),
            "year": int(pd.Timestamp(start).year),
            "period": pd.Timestamp(start).strftime("%m%d주차"),
        }
        for start in starts
    ]


def _factor_default_compare_index(catalog: list[dict], current_index: int, mode: str) -> int:
    if not catalog:
        return 0
    current_index = min(max(int(current_index), 0), len(catalog) - 1)
    if mode == "전년 동일 시즌":
        current = catalog[current_index]
        candidates = [
            (idx, item) for idx, item in enumerate(catalog)
            if int(item.get("year", 0)) == int(current.get("year", 0)) - 1
        ]
        if candidates:
            current_mmdd = pd.Timestamp(current["start"]).replace(year=2000)
            return min(
                candidates,
                key=lambda pair: abs(
                    (pd.Timestamp(pair[1]["start"]).replace(year=2000) - current_mmdd).days
                ),
            )[0]
    return max(0, current_index - 1)


def _factor_custom_period(start, end, label_prefix="") -> dict:
    """직접 지정한 시작일·종료일을 실적 요인 분석용 기간으로 변환합니다."""
    start, end = pd.Timestamp(start).normalize(), pd.Timestamp(end).normalize()
    day_count = int((end - start).days + 1)
    date_label = f"{start:%Y-%m-%d} ~ {end:%Y-%m-%d}"
    return {
        "key": f"D|{start:%Y-%m-%d}|{end:%Y-%m-%d}",
        "label": f"{label_prefix}{date_label} · {day_count}일",
        "start": start,
        "end": end,
        "year": int(start.year),
        "period": date_label,
    }


def _factor_custom_catalog(current_start, current_end, compare_start, compare_end):
    """직접 기간 비교와 동일 길이 최근 추이에 사용할 기간 목록을 생성합니다."""
    current_start = pd.Timestamp(current_start).normalize()
    current_end = pd.Timestamp(current_end).normalize()
    period_days = max(int((current_end - current_start).days + 1), 1)
    catalog = []
    for offset in range(5, -1, -1):
        period_start = current_start - pd.Timedelta(days=period_days * offset)
        period_end = period_start + pd.Timedelta(days=period_days - 1)
        catalog.append(_factor_custom_period(period_start, period_end))

    compare_period = _factor_custom_period(compare_start, compare_end, "비교 · ")
    keys = [item["key"] for item in catalog]
    if compare_period["key"] in keys:
        catalog[keys.index(compare_period["key"])] = compare_period
    else:
        catalog.insert(0, compare_period)

    current_key = _factor_custom_period(current_start, current_end)["key"]
    current_index = next(idx for idx, item in enumerate(catalog) if item["key"] == current_key)
    compare_index = next(
        idx for idx, item in enumerate(catalog) if item["key"] == compare_period["key"]
    )
    return catalog, current_index, compare_index


def _factor_period_rows(df: pd.DataFrame, period: dict) -> pd.DataFrame:
    if df is None or df.empty or "_date" not in df.columns:
        return pd.DataFrame(columns=df.columns if isinstance(df, pd.DataFrame) else [])
    dates = pd.to_datetime(df["_date"], errors="coerce").dt.normalize()
    return df.loc[
        dates.notna()
        & dates.between(period["start"], period["end"], inclusive="both")
    ].copy()


def _factor_promotion_filter(
    df: pd.DataFrame,
    mode: str,
    promotions_df: pd.DataFrame | None,
) -> pd.DataFrame:
    if df is None or df.empty or mode == "전체":
        return df.copy() if isinstance(df, pd.DataFrame) else pd.DataFrame()
    d = df.copy()
    mask = pd.Series(False, index=d.index, dtype=bool)
    promo_cols = [
        c for c in ["프로모션명", "프로모션", "보답프로그램", "행사명", "기획전명"]
        if c in d.columns
    ]
    if promo_cols:
        non_promo = {"", "-", "0", "x", "n", "no", "미진행", "일반", "일반기간", "해당없음", "없음", "nan", "none"}
        for col in promo_cols:
            values = d[col].fillna("").astype(str).str.strip().str.lower()
            mask |= ~values.isin(non_promo)
    if "_date" in d.columns and promotions_df is not None and not promotions_df.empty:
        dates = pd.to_datetime(d["_date"], errors="coerce").dt.normalize()
        for _, promo in promotions_df.iterrows():
            start = pd.to_datetime(promo.get("_start_date"), errors="coerce")
            end = pd.to_datetime(promo.get("_end_date"), errors="coerce")
            if pd.notna(start) and pd.notna(end):
                mask |= dates.between(start.normalize(), end.normalize(), inclusive="both")
    return d.loc[~mask if mode == "프로모션 제외" else mask].copy()


def _factor_numeric_sum(df: pd.DataFrame, column: str | None) -> float:
    if df is None or df.empty or not column or column not in df.columns:
        return 0.0
    return float(pd.to_numeric(df[column], errors="coerce").fillna(0).sum())


def _factor_basic_metrics(
    product_rows: pd.DataFrame,
    send_rows: pd.DataFrame,
    top30_keys: set[str],
) -> dict:
    mix = _product_mix_period_metrics(product_rows, send_rows, top30_keys)
    # 실적 요인 분석만 주간/월간과 동일하게 신규(타겟)을 유사신규에 합산합니다.
    # 공용 상품 구성 비교 메뉴의 집계 기준은 변경하지 않습니다.
    operation_mix = _weekly_operation_mix(product_rows)
    for name in ("유사신규", "신규"):
        mix[f"{name}_개수"] = operation_mix[name]["count"]
        mix[f"{name}_비중"] = operation_mix[name]["share"] * 100
    send_col = first_col(send_rows, ["발송 성공 건수", "총 발송 건수"]) if not send_rows.empty else None
    click_col = first_col(send_rows, ["클릭 수(uniq)", "클릭 수"]) if not send_rows.empty else None
    sent = _factor_numeric_sum(send_rows, send_col)
    clicks = _factor_numeric_sum(send_rows, click_col)
    orders = _factor_numeric_sum(send_rows, "주문건수")
    amount = _factor_numeric_sum(send_rows, "주문금액")
    if amount == 0 and product_rows is not None and not product_rows.empty:
        amount = _factor_numeric_sum(product_rows, "주문금액")
    product_keys = _product_mix_product_keys(product_rows)
    return {
        **mix,
        "발송횟수": _unique_send_count(send_rows),
        "편성건수": int(len(product_rows)),
        "고유상품수": int(product_keys[product_keys.ne("")].nunique()) if not product_keys.empty else 0,
        "발송건수": sent,
        "클릭수": clicks,
        "주문건수": orders,
        "주문금액": amount,
        "CTR": clicks / sent if sent else 0.0,
        "CVR": orders / clicks if clicks else 0.0,
        "객단가": amount / orders if orders else 0.0,
        "SPM": amount / sent if sent else 0.0,
    }


def _factor_normalize_target_columns(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy() if isinstance(df, pd.DataFrame) else pd.DataFrame()
    if d.empty:
        return d
    d["_fa_gender"] = (
        d.get("성별", pd.Series("", index=d.index)).fillna("").astype(str).str.strip()
        .replace({"남": "남성", "남자": "남성", "여": "여성", "여자": "여성"})
    )
    d["_fa_age"] = d.get("연령", pd.Series("", index=d.index)).map(clean_identifier_value)
    raw_seg = d.get("SEG", pd.Series("", index=d.index)).map(clean_identifier_value)
    d["_fa_seg"] = raw_seg.map(
        lambda value: "" if not value else (value if str(value).upper().startswith("SEG") else f"SEG{value}")
    )
    return d


def _factor_group_metrics(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    if df is None or df.empty or any(key not in df.columns for key in keys):
        return pd.DataFrame(columns=keys + ["발송횟수", "발송건수", "클릭수", "주문건수", "주문금액", "CTR", "SPM"])
    send_col = first_col(df, ["발송 성공 건수", "총 발송 건수"])
    click_col = first_col(df, ["클릭 수(uniq)", "클릭 수"])
    work = df.copy()
    work["_fa_sent"] = (
        pd.to_numeric(work[send_col], errors="coerce").fillna(0)
        if send_col else 0.0
    )
    work["_fa_click"] = (
        pd.to_numeric(work[click_col], errors="coerce").fillna(0)
        if click_col else 0.0
    )
    work["_fa_orders"] = pd.to_numeric(
        work.get("주문건수", pd.Series(0, index=work.index)), errors="coerce"
    ).fillna(0)
    work["_fa_amount"] = pd.to_numeric(
        work.get("주문금액", pd.Series(0, index=work.index)), errors="coerce"
    ).fillna(0)
    work["_send_run_key"] = _send_run_key_series(work)
    grouped = work.groupby(keys, as_index=False, dropna=False).agg(
        발송횟수=("_send_run_key", "nunique"),
        발송건수=("_fa_sent", "sum"),
        클릭수=("_fa_click", "sum"),
        주문건수=("_fa_orders", "sum"),
        주문금액=("_fa_amount", "sum"),
    )
    grouped["CTR"] = safe_div(grouped["클릭수"], grouped["발송건수"])
    grouped["SPM"] = safe_div(grouped["주문금액"], grouped["발송건수"])
    return grouped


def _factor_compare_groups(current: pd.DataFrame, previous: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    cur = _factor_group_metrics(current, keys).rename(columns={
        c: f"현재_{c}" for c in ["발송횟수", "발송건수", "클릭수", "주문건수", "주문금액", "CTR", "SPM"]
    })
    prev = _factor_group_metrics(previous, keys).rename(columns={
        c: f"비교_{c}" for c in ["발송횟수", "발송건수", "클릭수", "주문건수", "주문금액", "CTR", "SPM"]
    })
    out = cur.merge(prev, on=keys, how="outer")
    for key in keys:
        out[key] = out[key].fillna("")
    metric_columns = [
        f"{prefix}_{metric}"
        for prefix in ["현재", "비교"]
        for metric in ["발송횟수", "발송건수", "클릭수", "주문건수", "주문금액", "CTR", "SPM"]
    ]
    for column in metric_columns:
        if column in out.columns:
            out[column] = pd.to_numeric(out[column], errors="coerce").fillna(0)
    for metric in ["CTR", "SPM", "주문금액", "발송건수"]:
        out[f"{metric}_증감"] = out[f"현재_{metric}"] - out[f"비교_{metric}"]
    return out


def _factor_operation_label(group: pd.DataFrame) -> str:
    labels = _weekly_normalize_operation_labels(group)
    if labels is None:
        return "-"
    values = [v for v in labels.fillna("").astype(str).str.strip().tolist() if v]
    return values[-1] if values else "-"


def _factor_period_product_table(
    all_products: pd.DataFrame,
    period_products: pd.DataFrame,
    history_end,
    mms_products: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """선택 기간의 상품 실적을 실제 발송 회차별로 표시하고 과거 이력과 비교합니다."""
    columns = [
        "알파코드", "쇼라코드", "상품명", "상품 구분",
        "기간 회차", "발송일", "시간대", "타겟", "누적 MMS 발송횟수",
        "회차 실적", "이전 평균실적", "평균 대비", "실적 구분",
        "이전 최고실적", "최고 대비",
        "회차 판매가", "이전 평균 판매가", "평균가 대비", "평균가 구분",
        "최고실적 당시 판매가", "최고실적가 대비", "최고실적가 구분",
    ]
    if period_products is None or period_products.empty:
        return pd.DataFrame(columns=columns)

    def _prepare(source: pd.DataFrame) -> pd.DataFrame:
        work = source.copy()
        work["_fa_key"] = _product_mix_product_keys(work)
        work["_fa_date"] = pd.to_datetime(
            work.get("_date", pd.Series(pd.NaT, index=work.index)), errors="coerce"
        )
        price_col = first_col(
            work,
            ["멤버십혜택가", "멤버십 혜택가", "판매가", "행사가", "혜택가"],
        )
        work["_fa_price"] = (
            pd.to_numeric(
                work[price_col].astype(str).str.replace(",", "", regex=False),
                errors="coerce",
            ).fillna(0)
            if price_col else 0.0
        )
        work["_fa_amount"] = pd.to_numeric(
            work.get("주문금액", pd.Series(0, index=work.index)), errors="coerce"
        ).fillna(0)
        time_col = first_col(work, ["시간대", "_time", "발송시간", "시간"])
        work["_fa_time"] = (
            work[time_col].map(_v4482_time_key)
            if time_col else pd.Series("", index=work.index, dtype="object")
        )
        work["_fa_send_run"] = _send_run_key_series(work)
        return work[work["_fa_key"].ne("")].copy()

    period = _prepare(period_products)
    history = _prepare(all_products)
    mms_history = _prepare(mms_products if mms_products is not None else all_products)
    cutoff = pd.Timestamp(history_end)
    history = history[
        history["_fa_date"].notna()
        & history["_fa_date"].le(cutoff)
    ].copy()
    mms_history = mms_history[
        mms_history["_fa_date"].notna()
        & mms_history["_fa_date"].le(cutoff)
    ].copy()
    if period.empty:
        return pd.DataFrame(columns=columns)

    history_runs = (
        history.groupby(
            ["_fa_key", "_fa_send_run", "_fa_price"],
            as_index=False,
            dropna=False,
        ).agg(
            _fa_amount=("_fa_amount", "sum"),
            _fa_date=("_fa_date", "min"),
        )
        if not history.empty
        else pd.DataFrame(
            columns=["_fa_key", "_fa_send_run", "_fa_price", "_fa_amount", "_fa_date"]
        )
    )

    period_counts = period.groupby("_fa_key")["_fa_send_run"].nunique().to_dict()
    period_totals = period.groupby("_fa_key")["_fa_amount"].sum().to_dict()
    period_orders = {}
    for product_key, product_rows in period.groupby("_fa_key", sort=False):
        run_order = (
            product_rows[["_fa_send_run", "_fa_date", "_fa_time"]]
            .drop_duplicates("_fa_send_run")
            .sort_values(["_fa_date", "_fa_time", "_fa_send_run"], kind="stable")
        )
        period_orders[product_key] = {
            str(run_key): index + 1
            for index, run_key in enumerate(run_order["_fa_send_run"].tolist())
        }

    cumulative_mms_counts = (
        mms_history.groupby("_fa_key")["_fa_send_run"].nunique().to_dict()
        if not mms_history.empty else {}
    )

    def _change_ratio(current: float, base: float):
        if pd.isna(base) or float(base) == 0:
            return pd.NA
        return (float(current) - float(base)) / abs(float(base))

    def _percent_value(value) -> float:
        return float(value) * 100 if pd.notna(value) else float("nan")

    def _performance_label(value) -> str:
        if pd.isna(value):
            return "-"
        if float(value) > 0.10:
            return "상승"
        if float(value) < -0.10:
            return "하락"
        return "유지"

    def _price_label(change_ratio) -> str:
        if pd.isna(change_ratio):
            return "-"
        if float(change_ratio) > 0.02:
            return "상승"
        if float(change_ratio) < -0.02:
            return "하락"
        return "유지"

    def _targets(group: pd.DataFrame) -> str:
        values = []
        for _, item in group.iterrows():
            value = target_label(item)
            if value and value not in values:
                values.append(value)
        return " / ".join(values) if values else "-"

    rows = []
    for (product_key, send_run, current_price), group in period.groupby(
        ["_fa_key", "_fa_send_run", "_fa_price"], sort=False, dropna=False
    ):
        group = group.sort_values(["_fa_date", "_fa_time"], kind="stable")
        current_amount = float(group["_fa_amount"].sum())
        send_run = str(send_run)

        product_history = history_runs[history_runs["_fa_key"].eq(product_key)].copy()
        if send_run.startswith("ROW|"):
            run_date = group["_fa_date"].dropna().min()
            prior_history = product_history[
                product_history["_fa_date"].lt(run_date)
            ].copy() if pd.notna(run_date) else product_history.iloc[0:0].copy()
        else:
            prior_history = product_history[
                ~product_history["_fa_send_run"].astype(str).str.startswith("ROW|")
                & product_history["_fa_send_run"].astype(str).lt(send_run)
            ].copy()

        is_first_operation = prior_history.empty
        if is_first_operation:
            best_amount = average_amount = float("nan")
            best_price = average_price = float("nan")
        else:
            best_row = prior_history.loc[prior_history["_fa_amount"].idxmax()]
            best_amount = float(best_row["_fa_amount"])
            best_price = float(best_row["_fa_price"] or 0)
            average_amount = float(prior_history["_fa_amount"].mean())
            valid_prior_prices = pd.to_numeric(
                prior_history["_fa_price"], errors="coerce"
            )
            valid_prior_prices = valid_prior_prices[valid_prior_prices.gt(0)]
            average_price = (
                float(valid_prior_prices.mean())
                if not valid_prior_prices.empty else float("nan")
            )

        current_price = float(current_price or 0)
        average_change = _change_ratio(current_amount, average_amount)
        best_change = _change_ratio(current_amount, best_amount)
        average_price_change = _change_ratio(current_price, average_price)
        best_price_change = _change_ratio(current_price, best_price)

        latest = group.iloc[-1]
        run_date = group["_fa_date"].dropna().min()
        alpha = clean_identifier_value(latest.get("알파코드", ""))
        shora = clean_identifier_value(latest.get("쇼라코드", ""))
        name = str(latest.get("상품명", "") or "").strip()
        rows.append({
            "알파코드": alpha or "-",
            "쇼라코드": shora or "-",
            "상품명": name or "-",
            "상품 구분": _factor_operation_label(group),
            "기간 회차": (
                f'{int(period_orders.get(product_key, {}).get(send_run, 1))}'
                f'/{int(period_counts.get(product_key, 0))}'
            ),
            "발송일": run_date.date() if pd.notna(run_date) else None,
            "시간대": str(latest.get("_fa_time", "") or "-") or "-",
            "타겟": _targets(group),
            "누적 MMS 발송횟수": int(cumulative_mms_counts.get(product_key, 0)),
            "회차 실적": current_amount,
            "이전 평균실적": average_amount,
            "평균 대비": _percent_value(average_change),
            "실적 구분": "최초 운영" if is_first_operation else _performance_label(average_change),
            "이전 최고실적": best_amount,
            "최고 대비": _percent_value(best_change),
            "회차 판매가": current_price if current_price > 0 else float("nan"),
            "이전 평균 판매가": average_price if pd.notna(average_price) and average_price > 0 else float("nan"),
            "평균가 대비": _percent_value(average_price_change),
            "평균가 구분": "최초 운영" if is_first_operation else _price_label(average_price_change),
            "최고실적 당시 판매가": best_price if pd.notna(best_price) and best_price > 0 else float("nan"),
            "최고실적가 대비": _percent_value(best_price_change),
            "최고실적가 구분": "최초 운영" if is_first_operation else _price_label(best_price_change),
            "_product_total_sort": float(period_totals.get(product_key, 0)),
            "_product_sort": product_key,
            "_run_date_sort": run_date,
            "_run_time_sort": str(latest.get("_fa_time", "") or ""),
        })

    return (
        pd.DataFrame(rows)
        .sort_values(
            ["_product_total_sort", "_product_sort", "_run_date_sort", "_run_time_sort"],
            ascending=[False, True, True, True],
            kind="stable",
        )
        .drop(columns=["_product_total_sort", "_product_sort", "_run_date_sort", "_run_time_sort"])
        .reset_index(drop=True)[columns]
    )


def _factor_composition_table(current: dict, previous: dict) -> pd.DataFrame:
    labels = [
        "재편성", "유사신규", "신규", "300만원 이상 상품", "100만원 미만 상품",
        "최저가 미확보 상품", "TOP30 상품 포함",
    ]
    inverse = {"100만원 미만 상품", "최저가 미확보 상품"}
    neutral = {"재편성", "유사신규", "신규"}
    rows = []
    for label in labels:
        prev_count = int(previous.get(f"{label}_개수", 0) or 0)
        cur_count = int(current.get(f"{label}_개수", 0) or 0)
        prev_share = previous.get(f"{label}_비중", pd.NA)
        cur_share = current.get(f"{label}_비중", pd.NA)
        delta = (
            float(cur_share) - float(prev_share)
            if pd.notna(cur_share) and pd.notna(prev_share) else pd.NA
        )
        if label in neutral:
            judgment = "구성 변화" if pd.notna(delta) and abs(delta) >= 0.1 else "유사"
        else:
            score = -float(delta) if label in inverse and pd.notna(delta) else (float(delta) if pd.notna(delta) else 0)
            judgment = "상승 요인" if score > 0.1 else ("하락 요인" if score < -0.1 else "유사")
        rows.append({
            "구분": "유사신규 / 신규(타겟)" if label == "유사신규" else label,
            "비교 기간": f"{prev_count:,}개 ({float(prev_share):.1f}%)" if pd.notna(prev_share) else f"{prev_count:,}개 (-)",
            "기준 기간": f"{cur_count:,}개 ({float(cur_share):.1f}%)" if pd.notna(cur_share) else f"{cur_count:,}개 (-)",
            "개수 증감": cur_count - prev_count,
            "비중 증감(%p)": delta,
            "판단": judgment,
        })
    return pd.DataFrame(rows)


def _factor_message_first_line(
    send_rows: pd.DataFrame,
    material: str,
    messages_df: pd.DataFrame,
) -> str:
    if messages_df is None or messages_df.empty or send_rows is None or send_rows.empty:
        return "-"
    material = str(material or "").strip()
    source = send_rows.copy()
    source["_message_date"] = pd.to_datetime(source.get("_date"), errors="coerce")
    source["_message_time"] = (
        source["시간대"].map(_v4482_time_key) if "시간대" in source.columns else ""
    )
    source = source.sort_values(["_message_date", "_message_time"], kind="stable")
    latest = source.iloc[-1]
    date_key = latest["_message_date"].strftime("%Y-%m-%d") if pd.notna(latest["_message_date"]) else ""
    time_key = str(latest.get("_message_time", "") or "")
    if not date_key or not time_key:
        return "-"

    work = messages_df.copy()
    message_col = first_col(work, ["MMS문구", "MMS 문구", "발송문구", "문구"])
    if not message_col:
        return "-"
    if "_msg_date" in work.columns and date_key:
        work = work[work["_msg_date"].astype(str).eq(date_key)]
    if "_msg_time" in work.columns and time_key:
        work = work[work["_msg_time"].map(_v4482_time_key).eq(time_key)]
    if material and "_msg_material" in work.columns:
        material_match = work[
            work["_msg_material"].fillna("").astype(str).str.strip().eq(material)
        ]
        if not material_match.empty:
            work = material_match
    values = [clean_mms_message(value) for value in work[message_col].tolist()]
    values = [value for value in values if value]
    if not values:
        return "-"
    first_lines = [line.strip() for line in values[-1].splitlines() if line.strip()]
    return first_lines[0] if first_lines else "-"


def _factor_material_table(
    current_sends: pd.DataFrame,
    previous_sends: pd.DataFrame,
    messages_df: pd.DataFrame,
) -> pd.DataFrame:
    material_col = first_col(current_sends, ["소재", "소재명"])
    if not material_col:
        return pd.DataFrame()
    current = current_sends.copy().rename(columns={material_col: "_fa_material"})
    previous = previous_sends.copy()
    prev_material_col = first_col(previous, ["소재", "소재명"])
    if prev_material_col:
        previous = previous.rename(columns={prev_material_col: "_fa_material"})
    elif "_fa_material" not in previous.columns:
        previous["_fa_material"] = ""
    compared = _factor_compare_groups(current, previous, ["_fa_material"])
    target_source = _factor_normalize_target_columns(current)
    target_lookup = {}
    for material, group in target_source.groupby("_fa_material", dropna=False):
        labels = (
            group["_fa_gender"].astype(str) + " "
            + group["_fa_age"].astype(str) + " "
            + group["_fa_seg"].astype(str)
        ).str.strip()
        target_lookup[str(material)] = labels.mode().iloc[0] if not labels.mode().empty else "-"
    rows = []
    for _, row in compared.iterrows():
        material = str(row.get("_fa_material", "") or "-")
        material_send_rows = current[
            current["_fa_material"].fillna("").astype(str).eq(material)
        ]
        ctr_delta = float(row.get("CTR_증감", 0))
        spm_delta = float(row.get("SPM_증감", 0))
        score = ctr_delta * 100 + spm_delta / max(abs(float(row.get("비교_SPM", 0))), 1)
        rows.append({
            "소재": material,
            "대표 타겟": target_lookup.get(material, "-"),
            "MMS 문구 첫 줄": _factor_message_first_line(material_send_rows, material, messages_df),
            "CTR": float(row.get("현재_CTR", 0)),
            "CTR 증감(%p)": ctr_delta * 100,
            "SPM": float(row.get("현재_SPM", 0)),
            "SPM 증감(원)": spm_delta,
            "주문금액": float(row.get("현재_주문금액", 0)),
            "판단": "상승 기여" if score > 0.05 else ("하락 영향" if score < -0.05 else "유지"),
        })
    return pd.DataFrame(rows).sort_values("주문금액", ascending=False).reset_index(drop=True)


def _factor_operation_table(
    current_sends: pd.DataFrame,
    previous_sends: pd.DataFrame,
    current_products: pd.DataFrame,
    previous_products: pd.DataFrame,
) -> pd.DataFrame:
    rows = []
    for source_col, label in [("요일", "요일"), ("시간대", "시간대")]:
        if source_col not in current_sends.columns:
            continue
        compared = _factor_compare_groups(current_sends, previous_sends, [source_col])
        for _, row in compared.iterrows():
            amount_delta = float(row.get("주문금액_증감", 0))
            rows.append({
                "조건": label, "구분값": str(row.get(source_col, "-")),
                "발송횟수": int(row.get("현재_발송횟수", 0)),
                "CTR": float(row.get("현재_CTR", 0)),
                "CTR 증감(%p)": float(row.get("CTR_증감", 0)) * 100,
                "SPM": float(row.get("현재_SPM", 0)),
                "SPM 증감(원)": float(row.get("SPM_증감", 0)),
                "주문금액 증감": amount_delta,
                "판단": "상승 기여" if amount_delta > 0 else ("하락 영향" if amount_delta < 0 else "유지"),
            })
    if "전시순서" in current_products.columns:
        current_order = pd.to_numeric(current_products["전시순서"], errors="coerce")
        previous_order = pd.to_numeric(
            previous_products.get("전시순서", pd.Series(index=previous_products.index, dtype=float)),
            errors="coerce",
        )
        cur_amount = _factor_numeric_sum(current_products.loc[current_order.eq(1)], "주문금액")
        prev_amount = _factor_numeric_sum(previous_products.loc[previous_order.eq(1)], "주문금액")
        delta = cur_amount - prev_amount
        rows.append({
            "조건": "전시순서", "구분값": "1번 상품", "발송횟수": _unique_send_count(current_products.loc[current_order.eq(1)]),
            "CTR": pd.NA, "CTR 증감(%p)": pd.NA, "SPM": pd.NA, "SPM 증감(원)": pd.NA,
            "주문금액 증감": delta,
            "판단": "상승 기여" if delta > 0 else ("하락 영향" if delta < 0 else "유지"),
        })
    return pd.DataFrame(rows)


def _factor_driver_table(current: dict, previous: dict) -> pd.DataFrame:
    def _number(value):
        try:
            if value is None or pd.isna(value):
                return 0.0
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    def _rel(cur, prev):
        cur_value, prev_value = _number(cur), _number(prev)
        if prev_value:
            return (cur_value - prev_value) / abs(prev_value)
        return 1.0 if cur_value > 0 else 0.0

    def _judgment(score):
        return "상승 요인" if score > 0.005 else (
            "하락 요인" if score < -0.005 else "영향 제한적"
        )

    rows = []
    for label, key, unit in [
        ("발송횟수", "발송횟수", "회"),
        ("주문금액", "주문금액", "원"),
        ("발송건수", "발송건수", "건"),
        ("클릭수", "클릭수", "건"),
        ("CTR", "CTR", "%"),
        ("CVR", "CVR", "%"),
        ("SPM", "SPM", "소수"),
        ("객단가", "객단가", "원"),
    ]:
        prev_value, cur_value = _number(previous.get(key)), _number(current.get(key))
        score = _rel(cur_value, prev_value)
        if unit == "원":
            prev_text, cur_text = f"{prev_value:,.0f}원", f"{cur_value:,.0f}원"
            delta_text = f"{cur_value - prev_value:+,.0f}원 ({score * 100:+.1f}%)"
        elif unit in {"건", "회"}:
            prev_text, cur_text = f"{prev_value:,.0f}{unit}", f"{cur_value:,.0f}{unit}"
            delta_text = f"{cur_value - prev_value:+,.0f}{unit} ({score * 100:+.1f}%)"
        elif unit == "%":
            prev_text, cur_text = f"{prev_value * 100:.1f}%", f"{cur_value * 100:.1f}%"
            delta_text = f"{(cur_value - prev_value) * 100:+.1f}%p"
        else:
            prev_text, cur_text = f"{prev_value:.1f}", f"{cur_value:.1f}"
            delta_text = f"{cur_value - prev_value:+.1f} ({score * 100:+.1f}%)"
        rows.append({
            "요인": label,
            "비교 기간": prev_text,
            "기준 기간": cur_text,
            "증감": delta_text,
            "판단": _judgment(score),
            "_score": score,
        })

    for label, inverse in [
        ("최저가 미확보 상품", True),
        ("300만원 이상 상품", False),
        ("100만원 미만 상품", True),
    ]:
        prev_count = int(_number(previous.get(f"{label}_개수")))
        cur_count = int(_number(current.get(f"{label}_개수")))
        prev_share = _number(previous.get(f"{label}_비중"))
        cur_share = _number(current.get(f"{label}_비중"))
        share_delta = cur_share - prev_share
        score = (-1 if inverse else 1) * share_delta / 100
        rows.append({
            "요인": label,
            "비교 기간": f"{prev_count:,}개 ({prev_share:.1f}%)",
            "기준 기간": f"{cur_count:,}개 ({cur_share:.1f}%)",
            "증감": f"{cur_count - prev_count:+,}개 / {share_delta:+.1f}%p",
            "판단": _judgment(score),
            "_score": score,
        })

    return pd.DataFrame(rows)


def _factor_trend_table(
    products: pd.DataFrame,
    sends: pd.DataFrame,
    catalog: list[dict],
    current_index: int,
    send_type: str,
    promotion_mode: str,
    promotions_df: pd.DataFrame,
    top30_keys: set[str],
) -> pd.DataFrame:
    rows = []
    for period in catalog[max(0, current_index - 5): current_index + 1]:
        p = _factor_promotion_filter(
            apply_home_send_type_filter(_factor_period_rows(products, period), send_type),
            promotion_mode, promotions_df,
        )
        s = _factor_promotion_filter(
            apply_home_send_type_filter(_factor_period_rows(sends, period), send_type),
            promotion_mode, promotions_df,
        )
        metrics = _factor_basic_metrics(p, s, top30_keys)
        rows.append({
            "기간": period["label"], "주문금액": metrics["주문금액"],
            "CTR": metrics["CTR"], "SPM": metrics["SPM"],
            "300만원 이상 상품": int(metrics.get("300만원 이상 상품_개수", 0)),
            "100만원 미만 상품": int(metrics.get("100만원 미만 상품_개수", 0)),
        })
    trend = pd.DataFrame(rows)
    if not trend.empty:
        trend["주문금액 추이"] = trend["주문금액"].diff().map(
            lambda value: "-" if pd.isna(value) else ("상승" if value > 0 else ("하락" if value < 0 else "유지"))
        )
    return trend


def _build_factor_analysis_bundle(
    products: pd.DataFrame,
    sends: pd.DataFrame,
    messages: pd.DataFrame,
    promotions_df: pd.DataFrame,
    catalog: list[dict],
    current_index: int,
    compare_index: int,
    send_type: str,
    promotion_mode: str,
) -> dict:
    current_period, compare_period = catalog[current_index], catalog[compare_index]
    mms_products = apply_home_send_type_filter(products, "MMS")
    filtered_products = _factor_promotion_filter(
        apply_home_send_type_filter(products, send_type), promotion_mode, promotions_df
    )
    filtered_sends = _factor_promotion_filter(
        apply_home_send_type_filter(sends, send_type), promotion_mode, promotions_df
    )
    current_products = _factor_period_rows(filtered_products, current_period)
    previous_products = _factor_period_rows(filtered_products, compare_period)
    current_sends = _factor_period_rows(filtered_sends, current_period)
    previous_sends = _factor_period_rows(filtered_sends, compare_period)
    top30_keys = _product_mix_top30_keys(filtered_products)
    current_metrics = _factor_basic_metrics(current_products, current_sends, top30_keys)
    previous_metrics = _factor_basic_metrics(previous_products, previous_sends, top30_keys)

    target_current = _factor_normalize_target_columns(current_sends)
    target_previous = _factor_normalize_target_columns(previous_sends)
    target_table = _factor_compare_groups(target_current, target_previous, ["_fa_gender", "_fa_age"])

    return {
        "current_period": current_period,
        "compare_period": compare_period,
        "current_metrics": current_metrics,
        "previous_metrics": previous_metrics,
        "drivers": _factor_driver_table(current_metrics, previous_metrics),
        "current_product_analysis": _factor_period_product_table(
            filtered_products,
            current_products,
            current_period["end"],
            mms_products,
        ),
        "compare_product_analysis": _factor_period_product_table(
            filtered_products,
            previous_products,
            compare_period["end"],
            mms_products,
        ),
        "composition": _factor_composition_table(current_metrics, previous_metrics),
        "current_operation_performance": _monthly_operation_performance(current_products, include_target_new=True),
        "compare_operation_performance": _monthly_operation_performance(previous_products, include_target_new=True),
        "targets": target_table,
        "materials": _factor_material_table(current_sends, previous_sends, messages),
        "operations": _factor_operation_table(
            current_sends, previous_sends, current_products, previous_products
        ),
        "trend": _factor_trend_table(
            products, sends, catalog, current_index, send_type,
            promotion_mode, promotions_df, top30_keys,
        ),
        "current_products": current_products,
        "previous_products": previous_products,
        "current_sends": current_sends,
        "previous_sends": previous_sends,
    }


def _build_product_history_view_fast(products: pd.DataFrame, group_keys: list[str], selected_values: tuple) -> pd.DataFrame:
    history_mask = pd.Series(True, index=products.index)
    for key, value in zip(group_keys, selected_values):
        if pd.isna(value):
            history_mask &= products[key].isna()
        else:
            history_mask &= products[key].astype(str).eq(str(value))
    history = products[history_mask].sort_values("_date", ascending=False).copy()
    if history.empty:
        return history
    history["발송일"] = history["_date"].dt.strftime("%Y-%m-%d")
    history["타겟"] = history.apply(target_label, axis=1)
    history["프로모션"] = history.apply(promotion_label, axis=1)
    history_cols = [
        c for c in [
            "발송일", "타겟", "캠페인명", "소재", "정상가", "멤버십혜택가",
            "할인율", "주문건수", "주문수량", "주문금액", "발송일 최저가", "프로모션",
        ] if c in history.columns
    ]
    view = history[history_cols].copy()
    for col in ["정상가", "멤버십혜택가", "주문금액", "발송일 최저가"]:
        if col in view.columns:
            view[col] = view[col].map(format_integer_price)
    if "할인율" in view.columns:
        def _fmt_discount(value):
            try:
                numeric = float(value)
                return f"{numeric * 100:.0f}%" if numeric <= 1 else f"{numeric:.0f}%"
            except (TypeError, ValueError):
                return "-"
        view["할인율"] = view["할인율"].map(_fmt_discount)
    return view


@st.cache_data(show_spinner=False)
def _load_schedule_candidate_upload_cached(file_bytes: bytes, file_name: str) -> pd.DataFrame:
    if file_name.lower().endswith(".csv"):
        return pd.read_csv(io.BytesIO(file_bytes))
    return pd.read_excel(io.BytesIO(file_bytes))


def _build_schedule_history_status_fast(
    candidates: pd.DataFrame,
    products: pd.DataFrame,
    history_index: dict | None = None,
) -> pd.DataFrame:
    history_columns = [
        "알파코드", "쇼라코드", "상품명", "정상가", "행사가", "할인율",
        "발송이력", "운영횟수", "최근발송일", "평균주문금액",
    ]
    if candidates is None or candidates.empty:
        return pd.DataFrame(columns=history_columns)
    valid = candidates[candidates["상품명"].astype(str).str.strip().ne("")].copy()
    if history_index is None:
        history_index = _build_schedule_history_index(products)
    rows = []
    for _, candidate in valid.iterrows():
        hist = match_candidate_history(candidate, products, history_index)
        rows.append({
            "알파코드": clean_identifier_value(candidate.get("알파코드", "")),
            "쇼라코드": clean_identifier_value(candidate.get("쇼라코드", "")),
            "상품명": str(candidate.get("상품명", "")).strip(),
            "정상가": float(candidate.get("정상가", 0) or 0),
            "행사가": float(candidate.get("행사가", 0) or 0),
            "할인율": candidate.get("할인율", "-"),
            "발송이력": "있음" if not hist.empty else "없음",
            "운영횟수": int(len(hist)),
            "최근발송일": hist["_date"].max().strftime("%Y-%m-%d") if not hist.empty else "-",
            "평균주문금액": float(hist["주문금액"].mean()) if not hist.empty else 0,
        })
    return pd.DataFrame(rows, columns=history_columns)


def _build_schedule_result_assets(result: pd.DataFrame, detail_map: dict) -> dict:
    result_cols = [
        "발송일", "시간대", "타겟", "전시순서",
        "알파코드", "쇼라코드", "상품명", "정상가", "행사가", "할인율",
    ]
    copy_view = result[[c for c in result_cols if c in result.columns]].copy()
    for col in ["정상가", "행사가"]:
        if col in copy_view.columns:
            copy_view[col] = copy_view[col].map(format_integer_price)

    csv_bytes = copy_view.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
    excel_buffer = io.BytesIO()
    with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
        copy_view.to_excel(writer, index=False, sheet_name="편성안")

    groups = []
    group_cols = [c for c in ["발송일", "시간대", "타겟"] if c in result.columns]
    for group_key, group in result.groupby(group_cols, sort=False):
        if not isinstance(group_key, tuple):
            group_key = (group_key,)
        main_view = group[[
            "전시순서", "알파코드", "쇼라코드", "상품명", "정상가", "행사가", "할인율"
        ]].copy()
        for col in ["정상가", "행사가"]:
            if col in main_view.columns:
                main_view[col] = main_view[col].map(format_integer_price)

        items = []
        for _, row in group.iterrows():
            detail_key = (
                str(row["발송일"]), str(row["시간대"]), str(row["타겟"]),
                str(row["알파코드"]), str(row["쇼라코드"]), str(row["상품명"]),
            )
            metrics = detail_map.get(detail_key, {})
            target_display = pd.DataFrame()
            history_view = pd.DataFrame()
            if metrics and metrics.get("이력여부") != "신규":
                target_display = schedule_target_summary(metrics.get("이력", pd.DataFrame()))
                if not target_display.empty:
                    target_display = target_display.copy()
                    for col in ["평균매출", "최고매출"]:
                        if col in target_display.columns:
                            target_display[col] = target_display[col].map(format_integer_price)
                history_view = schedule_history_table(
                    metrics.get("이력", pd.DataFrame()), float(row["행사가"])
                )
                if not history_view.empty:
                    history_view = history_view.copy()
                    for col in ["멤버십혜택가", "현재가 대비", "주문금액"]:
                        if col in history_view.columns:
                            history_view[col] = history_view[col].map(format_integer_price)
            items.append({
                "row": row.to_dict(),
                "metrics": metrics,
                "target_display": target_display,
                "history_view": history_view,
            })
        groups.append({
            "label": " · ".join(str(x) for x in group_key),
            "main_view": main_view,
            "items": items,
        })

    return {
        "copy_view": copy_view,
        "csv_bytes": csv_bytes,
        "excel_bytes": excel_buffer.getvalue(),
        "groups": groups,
    }

# ─────────────────────────────────────────────────────────────────────────────
# 데이터 연결
# ─────────────────────────────────────────────────────────────────────────────
DEFAULT_GOOGLE_SHEET_URL = (
    "https://docs.google.com/spreadsheets/d/"
    "1I8sAfs8kfMAFThHa_o-aeb2GLWLbFtxf3FxBhA8q-tQ/edit?gid=0#gid=0"
)

if "products" not in st.session_state:
    st.session_state.products = None
    st.session_state.sends = None
    st.session_state.source_name = None
    st.session_state.synced_at = None
    st.session_state.google_sync_error = None
    st.session_state.lowest = pd.DataFrame()
    st.session_state.messages = pd.DataFrame(columns=["발송일", "시간대", "캠페인명", "MMS문구"])
    st.session_state.promotions = pd.DataFrame(columns=["프로모션명", "_start_date", "_end_date", "스킴"])
    st.session_state.schedule_exclusion_rules = pd.DataFrame(columns=["구분", "조건값", "제외타겟", "비고"])
    st.session_state.overall_performance = pd.DataFrame(columns=["일자", "주문금액", "_date"])
    st.session_state.material_age_raw = pd.DataFrame()
    st.session_state.material_region_raw = pd.DataFrame()
    st.session_state.auto_sync_attempted = False
    st.session_state.data_version = None
    st.session_state.uploaded_file_signature = None

if "data_version" not in st.session_state:
    st.session_state.data_version = None
if "uploaded_file_signature" not in st.session_state:
    st.session_state.uploaded_file_signature = None
if "schedule_exclusion_rules" not in st.session_state:
    st.session_state.schedule_exclusion_rules = pd.DataFrame(columns=["구분", "조건값", "제외타겟", "비고"])
if "overall_performance" not in st.session_state:
    st.session_state.overall_performance = pd.DataFrame(columns=["일자", "주문금액", "_date"])
if "material_age_raw" not in st.session_state:
    st.session_state.material_age_raw = pd.DataFrame()
if "material_region_raw" not in st.session_state:
    st.session_state.material_region_raw = pd.DataFrame()

st.sidebar.markdown(
    """
    <div style="padding: 0.15rem 0 1rem 0;">
        <div style="font-size: 24px; font-weight: 800; letter-spacing: -0.5px; line-height: 1.3;">
            MMS AI 대시보드
        </div>
        <div style="font-size: 13px; color: #6b7280; line-height: 1.55; margin-top: 5px;">
            MMS 일일·주간·월간 실적 및<br>상품 인사이트 통합 분석
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

source = st.sidebar.radio(
    "데이터 연결",
    ["구글시트 자동연동", "엑셀 업로드"],
    index=0,
)

if source == "구글시트 자동연동":
    sheet_url = st.sidebar.text_input(
        "🔗 구글시트 링크",
        value=DEFAULT_GOOGLE_SHEET_URL,
    )

    # 앱 최초 실행 시 자동 동기화
    if not st.session_state.auto_sync_attempted:
        st.session_state.auto_sync_attempted = True
        try:
            with st.spinner("구글시트 최신 데이터를 자동으로 불러오는 중입니다."):
                sync_google_sheet(sheet_url)
        except Exception as exc:
            st.session_state.google_sync_error = str(exc)

    if st.sidebar.button("🔄 지금 새로고침", use_container_width=True):
        try:
            with st.spinner("구글시트 최신 데이터를 다시 불러오는 중입니다."):
                sync_google_sheet(sheet_url, force=True)
            st.sidebar.success("최신 데이터로 갱신했습니다.")
            st.rerun()
        except Exception as exc:
            st.session_state.google_sync_error = str(exc)
            st.sidebar.error(f"새로고침 실패: {exc}")

    st.sidebar.caption("자동 갱신 주기: 5분")
    if st.session_state.google_sync_error:
        st.sidebar.warning(
            "구글시트 자동연동에 실패했습니다. "
            "공유 권한과 탭 이름(상품, 소재)을 확인하거나 엑셀 업로드를 이용해주세요."
        )
        with st.sidebar.expander("오류 상세"):
            st.code(st.session_state.google_sync_error)

else:
    uploaded = st.sidebar.file_uploader("📁 MMS 파일 업로드", type=["xlsx", "xlsm"])
    if uploaded is not None:
        try:
            uploaded_bytes = uploaded.getvalue()
            uploaded_signature = hashlib.sha256(uploaded_bytes).hexdigest()
            same_uploaded_source = (
                st.session_state.uploaded_file_signature == uploaded_signature
                and st.session_state.source_name == uploaded.name
                and st.session_state.products is not None
                and st.session_state.sends is not None
            )
            if not same_uploaded_source:
                products, sends, lowest, messages, promotions, operation_issues, schedule_exclusion_rules, overall_performance, material_age_raw, material_region_raw = load_excel_bytes(uploaded_bytes)
                st.session_state.products = products
                st.session_state.sends = sends
                st.session_state.lowest = lowest
                st.session_state.messages = messages
                st.session_state.promotions = promotions
                st.session_state.operation_issues = operation_issues
                st.session_state.schedule_exclusion_rules = schedule_exclusion_rules
                st.session_state.overall_performance = overall_performance
                st.session_state.material_age_raw = material_age_raw
                st.session_state.material_region_raw = material_region_raw
                # 업로드 파일이 바뀌면 이전 자동 편성 결과를 초기화해 최신 규칙과 혼동되지 않게 합니다.
                st.session_state.schedule_result = pd.DataFrame()
                st.session_state.schedule_detail_map = {}
                st.session_state.source_name = uploaded.name
                st.session_state.synced_at = datetime.now()
                st.session_state.uploaded_file_signature = uploaded_signature
                st.session_state.data_version = f"excel:{uploaded_signature}"
                st.session_state.google_sync_error = None
        except Exception as exc:
            st.sidebar.error(f"파일을 불러오지 못했습니다: {exc}")

if st.session_state.products is None or st.session_state.sends is None:
    st.info(
        "구글시트 자동연동을 확인 중입니다. 연결되지 않으면 "
        "왼쪽에서 엑셀 업로드로 전환해주세요."
    )
    st.stop()

products = st.session_state.products
sends = st.session_state.sends
lowest = st.session_state.get("lowest", pd.DataFrame())
messages = st.session_state.get(
    "messages", pd.DataFrame(columns=["발송일", "시간대", "캠페인명", "MMS문구"])
)
promotions = st.session_state.get("promotions", pd.DataFrame(columns=["프로모션명", "_start_date", "_end_date", "스킴"]))
schedule_exclusion_rules = st.session_state.get(
    "schedule_exclusion_rules",
    pd.DataFrame(columns=["구분", "조건값", "제외타겟", "비고"]),
)
overall_performance = st.session_state.get(
    "overall_performance",
    pd.DataFrame(columns=["일자", "주문금액", "_date"]),
)
material_age_raw = st.session_state.get("material_age_raw", pd.DataFrame())
material_region_raw = st.session_state.get("material_region_raw", pd.DataFrame())


# ─────────────────────────────────────────────────────────────────────────────
# SEG V1 → V2 개선효과 분석
# - 기간 기반 AS-IS / TO-BE 비교
# - CTR / SPM / 주문금액·만건 / 주문건수·만건 모수 보정 지표
# - 프로모션·요일·시간대 통제 옵션
# ─────────────────────────────────────────────────────────────────────────────
def _segv_prepare_period(
    source: pd.DataFrame,
    start_date,
    end_date,
    promotions_df: pd.DataFrame | None = None,
    exclude_promotion: bool = False,
) -> pd.DataFrame:
    """SEG 효과분석용 발송 데이터를 표준 컬럼으로 변환합니다.

    - CTR 분모: 발송 성공 건수(없으면 총 발송 건수)
    - SPM/만건당 지표 분모: 총 발송 건수(없으면 발송 성공 건수)
    - 원본 주차가 있으면 그대로 보존해 주차별 추이에 사용
    """
    cols = [
        "_date", "_week", "_gender", "_age", "_seg", "_channel", "_sent", "_success",
        "_click", "_orders", "_amount", "_weekday", "_time",
    ]
    if source is None or source.empty:
        return pd.DataFrame(columns=cols)

    d = source.copy()
    if "_date" not in d.columns:
        return pd.DataFrame(columns=cols)
    d["_date"] = pd.to_datetime(d["_date"], errors="coerce").dt.normalize()
    start_ts = pd.to_datetime(start_date, errors="coerce")
    end_ts = pd.to_datetime(end_date, errors="coerce")
    if pd.isna(start_ts) or pd.isna(end_ts):
        return pd.DataFrame(columns=cols)
    start_ts, end_ts = start_ts.normalize(), end_ts.normalize()
    if start_ts > end_ts:
        start_ts, end_ts = end_ts, start_ts
    d = d[d["_date"].notna() & d["_date"].between(start_ts, end_ts, inclusive="both")].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)

    gender_col = first_col(d, ["성별", "Gender", "gender"])
    age_col = first_col(d, ["연령", "연령대", "Age", "age"])
    seg_col = first_col(d, ["SEG", "Seg", "seg", "세그", "세그먼트"])
    total_send_col = first_col(d, ["총 발송 건수", "발송건수", "발송 건수", "발송 성공 건수", "성공건수"])
    success_col = first_col(d, ["발송 성공 건수", "성공건수", "성공 건수", "총 발송 건수", "발송건수"])
    click_col = first_col(d, ["클릭 수(uniq)", "클릭수(Uniq)", "클릭수(uniq)", "클릭 수", "클릭수"])
    order_col = first_col(d, ["주문건수", "주문 건수"])
    amount_col = first_col(d, ["주문금액", "주문 금액", "매출", "매출액"])
    time_col = first_col(d, ["시간대", "발송시간", "시간"])
    weekday_col = first_col(d, ["요일"])
    week_col = first_col(d, ["주차", "주", "Week", "week"])
    channel_col = first_col(d, [
        "발송방식", "발송 방식", "발송채널", "발송 채널", "채널",
        "발송유형", "발송 유형", "메시지유형", "메시지 유형",
        "메시지타입", "메시지 타입", "발송타입", "발송 타입",
    ])

    if not all([gender_col, age_col, seg_col, total_send_col, success_col, click_col, order_col, amount_col]):
        return pd.DataFrame(columns=cols)

    out = pd.DataFrame(index=d.index)
    out["_date"] = d["_date"]

    def _gender_norm(value):
        raw = str(value or "").strip()
        low = raw.lower()
        if raw in {"남", "남자", "남성"} or low in {"m", "male"}:
            return "남성"
        if raw in {"여", "여자", "여성"} or low in {"f", "female"}:
            return "여성"
        return raw

    def _age_norm(value):
        s = clean_identifier_value(value)
        raw = str(value or "").strip()
        if "3040" in s or ("30" in raw and "40" in raw):
            return "3040"
        if "5060" in s or ("50" in raw and "60" in raw):
            return "5060"
        return s

    def _seg_norm(value):
        s = clean_identifier_value(value)
        m = re.search(r"(?:SEG)?\s*([123])(?:\D|$)", s, flags=re.I)
        return m.group(1) if m else ""

    def _time_norm(value):
        raw = str(value or "").strip()
        if not raw:
            return ""
        compact = re.sub(r"[^0-9]", "", raw)
        if re.fullmatch(r"\d{3,4}", compact):
            compact = compact.zfill(4)
            return f"{compact[:2]}:{compact[2:]}"
        m = re.search(r"(\d{1,2})\s*:\s*(\d{2})", raw)
        if m:
            return f"{int(m.group(1)):02d}:{m.group(2)}"
        return raw

    def _channel_norm(value):
        raw = str(value or "").strip()
        upper = raw.upper()
        if "RCS" in upper:
            return "RCS"
        if "MMS" in upper or "멀티미디어" in raw:
            return "MMS"
        return ""

    def _week_norm(value):
        raw = str(value or "").strip()
        low = raw.lower()
        # 원본/브라우저 계열 결측 표기(예: undefined, undefined주차, NaN 주차)를
        # 그대로 축 라벨로 내보내지 않고 빈값으로 정규화합니다.
        if (
            not raw
            or re.search(r"(?:^|\s)(?:undefined|null|nan|none|nat|<na>)(?:\s*주차)?(?:$|\s)", low)
            or any(token in low for token in ["undefined", "null", "<na>"])
        ):
            return ""
        if "주차" in raw:
            return raw
        m = re.fullmatch(r"(\d+(?:\.0)?)", raw)
        if m:
            try:
                return f"{int(float(m.group(1)))}주차"
            except Exception:
                pass
        return raw

    out["_gender"] = d[gender_col].map(_gender_norm)
    out["_age"] = d[age_col].map(_age_norm)
    out["_seg"] = d[seg_col].map(_seg_norm)

    # 발송방식 컬럼이 있으면 우선 사용하고, 비어 있거나 컬럼이 없으면
    # 캠페인/소재명 텍스트의 RCS·MMS 표기를 보조 기준으로 사용합니다.
    if channel_col:
        out["_channel"] = d[channel_col].map(_channel_norm)
    else:
        out["_channel"] = ""
    channel_text_cols = [
        c for c in ["캠페인명", "캠페인", "소재", "소재명", "메시지명", "발송명"]
        if c in d.columns
    ]
    if channel_text_cols:
        channel_text = (
            d[channel_text_cols].fillna("").astype(str)
            .agg(" ".join, axis=1)
        )
        fallback_channel = channel_text.map(_channel_norm)
        blank_channel = out["_channel"].eq("")
        out.loc[blank_channel, "_channel"] = fallback_channel.loc[blank_channel]
    # 기존 MMS 데이터처럼 별도 발송방식 표기가 없는 행은 MMS로 간주합니다.
    out.loc[out["_channel"].eq(""), "_channel"] = "MMS"

    out["_sent"] = num(d[total_send_col]).astype(float)
    out["_success"] = num(d[success_col]).astype(float)
    out["_click"] = num(d[click_col]).astype(float)
    out["_orders"] = num(d[order_col]).astype(float)
    out["_amount"] = num(d[amount_col]).astype(float)
    if weekday_col:
        out["_weekday"] = d[weekday_col].fillna("").astype(str).str.strip()
    else:
        weekday_map = {0: "월", 1: "화", 2: "수", 3: "목", 4: "금", 5: "토", 6: "일"}
        out["_weekday"] = out["_date"].dt.dayofweek.map(weekday_map)
    out["_time"] = d[time_col].map(_time_norm) if time_col else ""
    out["_week"] = d[week_col].map(_week_norm) if week_col else ""

    out = out[
        out["_gender"].isin(["남성", "여성"])
        & out["_age"].isin(["3040", "5060"])
        & out["_seg"].isin(["1", "2", "3"])
        & out["_sent"].gt(0)
    ].copy()

    # 성공건수가 0/누락인 행은 CTR 계산 시 총 발송건수로 안전하게 대체
    out.loc[out["_success"].le(0), "_success"] = out.loc[out["_success"].le(0), "_sent"]

    if exclude_promotion and promotions_df is not None and not promotions_df.empty and not out.empty:
        promo_mask = pd.Series(False, index=out.index)
        for _, prow in promotions_df.iterrows():
            ps = pd.to_datetime(prow.get("_start_date"), errors="coerce")
            pe = pd.to_datetime(prow.get("_end_date"), errors="coerce")
            if pd.isna(ps):
                continue
            ps = ps.normalize()
            pe = pe.normalize() if pd.notna(pe) else ps
            promo_mask |= out["_date"].between(ps, pe, inclusive="both")
        out = out[~promo_mask].copy()

    return out.reset_index(drop=True)[cols]


def _segv_apply_common_conditions(asis: pd.DataFrame, tobe: pd.DataFrame, controls: list[str]):
    """AS-IS/TO-BE에 모두 존재하는 요일·시간대만 남겨 비교 조건 차이를 줄입니다."""
    a, b = asis.copy(), tobe.copy()
    notes = []
    weekday_order = {d: i for i, d in enumerate(["월", "화", "수", "목", "금", "토", "일"])}
    if "공통 요일만 비교" in controls and not a.empty and not b.empty:
        common = set(a["_weekday"].dropna().astype(str)) & set(b["_weekday"].dropna().astype(str))
        common.discard("")
        if common:
            a = a[a["_weekday"].isin(common)].copy()
            b = b[b["_weekday"].isin(common)].copy()
            ordered = sorted(common, key=lambda x: weekday_order.get(x, 99))
            notes.append("공통 요일 " + ", ".join(ordered))
    if "공통 시간대만 비교" in controls and not a.empty and not b.empty:
        common = set(a["_time"].dropna().astype(str)) & set(b["_time"].dropna().astype(str))
        common.discard("")
        if common:
            a = a[a["_time"].isin(common)].copy()
            b = b[b["_time"].isin(common)].copy()
            notes.append("공통 시간대 " + ", ".join(sorted(common)))
    return a.reset_index(drop=True), b.reset_index(drop=True), notes


def _segv_summary(d: pd.DataFrame) -> dict:
    if d is None or d.empty:
        return {"sent": 0.0, "success": 0.0, "click": 0.0, "orders": 0.0, "amount": 0.0,
                "ctr": 0.0, "spm": 0.0, "amount_10k": 0.0, "orders_10k": 0.0}
    sent = float(pd.to_numeric(d["_sent"], errors="coerce").fillna(0).sum())
    success = float(pd.to_numeric(d["_success"], errors="coerce").fillna(0).sum())
    click = float(pd.to_numeric(d["_click"], errors="coerce").fillna(0).sum())
    orders = float(pd.to_numeric(d["_orders"], errors="coerce").fillna(0).sum())
    amount = float(pd.to_numeric(d["_amount"], errors="coerce").fillna(0).sum())
    return {
        "sent": sent,
        "success": success,
        "click": click,
        "orders": orders,
        "amount": amount,
        "ctr": click / success if success else 0.0,
        "spm": amount / sent if sent else 0.0,
        "amount_10k": amount / sent * 10_000 if sent else 0.0,
        "orders_10k": orders / sent * 10_000 if sent else 0.0,
    }


def _segv_group_summary(d: pd.DataFrame) -> pd.DataFrame:
    # SEG 비교표의 발송모수는 기간 누적합보다 회차당 평균이 운영 차이를 보기 적합합니다.
    # 단, SPM/만건당 지표는 기존과 동일하게 누적 발송모수를 분모로 계산합니다.
    cols = ["성별", "연령", "SEG", "발송횟수", "발송모수", "평균 발송모수", "발송성공건수", "클릭수", "주문건수", "주문금액", "CTR", "SPM", "주문금액/만건", "주문건수/만건"]
    if d is None or d.empty:
        return pd.DataFrame(columns=cols)
    work = d.copy()
    work["_send_run_key"] = _send_run_key_series(work)
    g = work.groupby(["_gender", "_age", "_seg"], as_index=False, dropna=False).agg(
        발송횟수=("_send_run_key", "nunique"),
        발송모수=("_sent", "sum"),
        발송성공건수=("_success", "sum"),
        클릭수=("_click", "sum"),
        주문건수=("_orders", "sum"),
        주문금액=("_amount", "sum"),
    )
    g["평균 발송모수"] = g["발송모수"].div(g["발송횟수"].replace(0, pd.NA)).fillna(0)
    g["CTR"] = g["클릭수"].div(g["발송성공건수"].replace(0, pd.NA)).fillna(0)
    g["SPM"] = g["주문금액"].div(g["발송모수"].replace(0, pd.NA)).fillna(0)
    g["주문금액/만건"] = g["주문금액"].div(g["발송모수"].replace(0, pd.NA)).fillna(0) * 10_000
    g["주문건수/만건"] = g["주문건수"].div(g["발송모수"].replace(0, pd.NA)).fillna(0) * 10_000
    g = g.rename(columns={"_gender": "성별", "_age": "연령", "_seg": "SEG"})
    order = {("남성", "3040"): 0, ("여성", "3040"): 1, ("남성", "5060"): 2, ("여성", "5060"): 3}
    g["_order"] = [order.get((x, y), 9) for x, y in zip(g["성별"], g["연령"])]
    g["_seg_order"] = pd.to_numeric(g["SEG"], errors="coerce")
    return g.sort_values(["_order", "_seg_order"]).drop(columns=["_order", "_seg_order"]).reset_index(drop=True)[cols]


def _segv_compare_table(asis_g: pd.DataFrame, tobe_g: pd.DataFrame) -> pd.DataFrame:
    base = pd.DataFrame(
        [(gender, age, str(seg))
         for gender, age in [("남성", "3040"), ("여성", "3040"), ("남성", "5060"), ("여성", "5060")]
         for seg in [1, 2, 3]],
        columns=["성별", "연령", "SEG"],
    )
    a = asis_g.rename(columns={c: f"A_{c}" for c in asis_g.columns if c not in ["성별", "연령", "SEG"]})
    b = tobe_g.rename(columns={c: f"B_{c}" for c in tobe_g.columns if c not in ["성별", "연령", "SEG"]})
    m = base.merge(a, on=["성별", "연령", "SEG"], how="left").merge(b, on=["성별", "연령", "SEG"], how="left")
    a_ok = pd.to_numeric(m.get("A_발송모수"), errors="coerce").fillna(0).gt(0)
    b_ok = pd.to_numeric(m.get("B_발송모수"), errors="coerce").fillna(0).gt(0)
    both = a_ok & b_ok

    out = pd.DataFrame({
        "구분": m["성별"] + " " + m["연령"],
        "SEG": "SEG" + m["SEG"].astype(str),
        "AS-IS CTR(%)": pd.to_numeric(m.get("A_CTR"), errors="coerce") * 100,
        "AS-IS SPM(원)": pd.to_numeric(m.get("A_SPM"), errors="coerce"),
        "AS-IS 주문금액(원)": pd.to_numeric(m.get("A_주문금액"), errors="coerce"),
        "AS-IS 평균 발송모수": pd.to_numeric(m.get("A_평균 발송모수"), errors="coerce"),
        "TO-BE CTR(%)": pd.to_numeric(m.get("B_CTR"), errors="coerce") * 100,
        "TO-BE SPM(원)": pd.to_numeric(m.get("B_SPM"), errors="coerce"),
        "TO-BE 주문금액(원)": pd.to_numeric(m.get("B_주문금액"), errors="coerce"),
        "TO-BE 평균 발송모수": pd.to_numeric(m.get("B_평균 발송모수"), errors="coerce"),
    })
    out["CTR 증감(p)"] = (out["TO-BE CTR(%)"] - out["AS-IS CTR(%)"]).where(both)
    out["SPM 증감(원)"] = (out["TO-BE SPM(원)"] - out["AS-IS SPM(원)"]).where(both)
    amt10_delta = pd.to_numeric(m.get("B_주문금액/만건"), errors="coerce") - pd.to_numeric(m.get("A_주문금액/만건"), errors="coerce")
    ord10_delta = pd.to_numeric(m.get("B_주문건수/만건"), errors="coerce") - pd.to_numeric(m.get("A_주문건수/만건"), errors="coerce")
    out["주문금액/만건 증감(원)"] = amt10_delta.where(both)
    out["주문건수/만건 증감(건)"] = ord10_delta.where(both)
    return out


def _segv_target_compare_table(asis_df: pd.DataFrame, tobe_df: pd.DataFrame) -> pd.DataFrame:
    """SEG 선택을 모두 해제했을 때 성별·연령대 단위로 합산한 전후 실적을 생성합니다."""
    target_base = pd.DataFrame(
        [(gender, age) for gender, age in [
            ("남성", "3040"), ("여성", "3040"), ("남성", "5060"), ("여성", "5060")
        ]],
        columns=["성별", "연령"],
    )

    def _summarize(source: pd.DataFrame) -> pd.DataFrame:
        columns = [
            "성별", "연령", "발송횟수", "발송모수", "평균 발송모수",
            "발송성공건수", "클릭수", "주문건수", "주문금액", "CTR", "SPM",
        ]
        if source is None or source.empty:
            return pd.DataFrame(columns=columns)
        work = source.copy()
        work["_send_run_key"] = _send_run_key_series(work)
        grouped = work.groupby(["_gender", "_age"], as_index=False, dropna=False).agg(
            발송횟수=("_send_run_key", "nunique"),
            발송모수=("_sent", "sum"),
            발송성공건수=("_success", "sum"),
            클릭수=("_click", "sum"),
            주문건수=("_orders", "sum"),
            주문금액=("_amount", "sum"),
        )
        grouped["평균 발송모수"] = grouped["발송모수"].div(
            grouped["발송횟수"].replace(0, pd.NA)
        ).fillna(0)
        grouped["CTR"] = grouped["클릭수"].div(
            grouped["발송성공건수"].replace(0, pd.NA)
        ).fillna(0)
        grouped["SPM"] = grouped["주문금액"].div(
            grouped["발송모수"].replace(0, pd.NA)
        ).fillna(0)
        grouped = grouped.rename(columns={"_gender": "성별", "_age": "연령"})
        return grouped[columns]

    asis_target = _summarize(asis_df)
    tobe_target = _summarize(tobe_df)
    asis_target = asis_target.rename(columns={
        column: f"A_{column}" for column in asis_target.columns
        if column not in ["성별", "연령"]
    })
    tobe_target = tobe_target.rename(columns={
        column: f"B_{column}" for column in tobe_target.columns
        if column not in ["성별", "연령"]
    })
    merged = target_base.merge(asis_target, on=["성별", "연령"], how="left").merge(
        tobe_target, on=["성별", "연령"], how="left"
    )
    asis_ok = pd.to_numeric(merged.get("A_발송모수"), errors="coerce").fillna(0).gt(0)
    tobe_ok = pd.to_numeric(merged.get("B_발송모수"), errors="coerce").fillna(0).gt(0)
    comparable = asis_ok & tobe_ok

    output = pd.DataFrame({
        "구분": merged["성별"] + " " + merged["연령"],
        "AS-IS CTR(%)": pd.to_numeric(merged.get("A_CTR"), errors="coerce") * 100,
        "AS-IS SPM(원)": pd.to_numeric(merged.get("A_SPM"), errors="coerce"),
        "AS-IS 평균 발송모수": pd.to_numeric(merged.get("A_평균 발송모수"), errors="coerce"),
        "TO-BE CTR(%)": pd.to_numeric(merged.get("B_CTR"), errors="coerce") * 100,
        "TO-BE SPM(원)": pd.to_numeric(merged.get("B_SPM"), errors="coerce"),
        "TO-BE 평균 발송모수": pd.to_numeric(merged.get("B_평균 발송모수"), errors="coerce"),
    })
    output["CTR 증감(p)"] = (
        output["TO-BE CTR(%)"] - output["AS-IS CTR(%)"]
    ).where(comparable)
    output["SPM 증감(원)"] = (
        output["TO-BE SPM(원)"] - output["AS-IS SPM(원)"]
    ).where(comparable)
    return output



def _segv_compare_table_html(compare_df: pd.DataFrame, show_seg_column: bool = True) -> str:
    """SEG 전후 비교표를 compact하게 표시하되 AS-IS / TO-BE / 증감 영역은 명확히 구분합니다."""
    if compare_df is None or compare_df.empty:
        return '<div class="segv-empty">비교 가능한 SEG 데이터가 없습니다.</div>'

    def _fmt(value, kind):
        try:
            if pd.isna(value):
                return "-"
            v = float(value)
        except Exception:
            return "-"
        if kind == "ctr":
            return f"{v:.1f}%"
        if kind == "spm":
            return f"{v:,.0f}"
        if kind == "sent":
            return f"{v/10000:.1f}만" if abs(v) >= 10000 else f"{v:,.0f}"
        if kind == "ctr_delta":
            return f"{v:+.1f}"
        if kind == "spm_delta":
            return f"{v:+,.0f}"
        return f"{v:,.0f}"

    def _delta_class(value):
        try:
            if pd.isna(value):
                return "delta-flat"
            v = float(value)
        except Exception:
            return "delta-flat"
        if v > 0:
            return "delta-up"
        if v < 0:
            return "delta-down"
        return "delta-flat"

    rows = []
    group_order = ["남성 3040", "여성 3040", "남성 5060", "여성 5060"]
    for group_name in group_order:
        group = compare_df[compare_df["구분"].astype(str).eq(group_name)].copy()
        if group.empty:
            continue
        if show_seg_column:
            group["_seg_sort"] = pd.to_numeric(group["SEG"].astype(str).str.extract(r"(\d+)", expand=False), errors="coerce")
            group = group.sort_values("_seg_sort")
        else:
            group = group.head(1)
        for idx, (_, row) in enumerate(group.iterrows()):
            target_cell = ""
            if idx == 0:
                rowspan = f' rowspan="{len(group)}"' if show_seg_column else ""
                target_cell = (
                    f'<td class="segv-target"{rowspan}>'
                    f'<b>{_html.escape(group_name.replace(" ", ""))}</b></td>'
                )
            seg_cell = (
                f'<td class="segv-seg">{_html.escape(str(row.get("SEG", "")))}</td>'
                if show_seg_column else ""
            )
            ctr_delta = row.get("CTR 증감(p)")
            spm_delta = row.get("SPM 증감(원)")
            rows.append(
                "<tr>"
                + target_cell
                + seg_cell
                + f'<td class="segv-asis-cell segv-group-start">{_fmt(row.get("AS-IS CTR(%)"), "ctr")}</td>'
                + f'<td class="segv-asis-cell">{_fmt(row.get("AS-IS SPM(원)"), "spm")}</td>'
                + f'<td class="segv-asis-cell">{_fmt(row.get("AS-IS 평균 발송모수"), "sent")}</td>'
                + f'<td class="segv-tobe-cell segv-group-start">{_fmt(row.get("TO-BE CTR(%)"), "ctr")}</td>'
                + f'<td class="segv-tobe-cell">{_fmt(row.get("TO-BE SPM(원)"), "spm")}</td>'
                + f'<td class="segv-tobe-cell">{_fmt(row.get("TO-BE 평균 발송모수"), "sent")}</td>'
                + f'<td class="segv-delta-cell segv-group-start {_delta_class(ctr_delta)}">{_fmt(ctr_delta, "ctr_delta")}</td>'
                + f'<td class="segv-delta-cell {_delta_class(spm_delta)}">{_fmt(spm_delta, "spm_delta")}</td>'
                + "</tr>"
            )

    seg_header = '<th class="segv-fixed-head" rowspan="2">SEG</th>' if show_seg_column else ""
    return f"""
    <style>
      .segv-table-wrap {{
        width:100%; overflow-x:auto; border:1px solid #dfe4ec; border-radius:11px;
        background:#fff; box-shadow:0 2px 8px rgba(25,42,70,.035); margin:2px 0 5px;
      }}
      table.segv-compare {{ width:100%; border-collapse:separate; border-spacing:0; min-width:790px; table-layout:fixed; font-size:14px; color:#111827; }}
      .segv-compare th, .segv-compare td {{ padding:5px 5px; height:30px; text-align:center; border-right:1px solid #e7eaf0; border-bottom:1px solid #e7eaf0; white-space:nowrap; line-height:1.15; }}
      .segv-compare thead th {{ font-weight:900; padding-top:6px; padding-bottom:6px; }}
      .segv-compare .segv-fixed-head {{ background:#f8fafc; color:#334155; width:72px; }}
      .segv-compare .segv-asis-head {{ background:#5f6672; color:#fff; font-size:15px; letter-spacing:.1px; }}
      .segv-compare .segv-tobe-head {{ background:#5b3fd4; color:#fff; font-size:15px; letter-spacing:.1px; border-left:3px solid #4431a8; }}
      .segv-compare .segv-delta-head {{ background:#1f3a5f; color:#fff; font-size:15px; letter-spacing:.1px; border-left:3px solid #142941; }}
      .segv-compare .segv-asis-sub {{ background:#e9edf2; color:#27313f; font-weight:900; }}
      .segv-compare .segv-tobe-sub {{ background:#e9e4ff; color:#3826b5; font-weight:900; }}
      .segv-compare .segv-delta-sub {{ background:#e5edf6; color:#173556; font-weight:900; }}
      .segv-compare .segv-sub-start {{ border-left:3px solid #bcc4cf !important; }}
      .segv-compare .segv-target {{ background:#f7f9fc; font-weight:900; width:68px; border-right:2px solid #d8dee8; color:#111827; font-size:15px; }}
      .segv-compare .segv-seg {{ font-weight:900; background:#fff; width:46px; }}
      .segv-compare .segv-asis-cell {{ background:#f4f6f8; font-weight:700; }}
      .segv-compare .segv-tobe-cell {{ background:#f4f1ff; font-weight:800; }}
      .segv-compare .segv-delta-cell {{ background:#fff; font-weight:900; }}
      .segv-compare td.segv-group-start {{ border-left:3px solid #d0d6df; }}
      .segv-compare td.segv-tobe-cell.segv-group-start {{ border-left-color:#b8abff; }}
      .segv-compare td.segv-delta-cell.segv-group-start {{ border-left-color:#b6c7d9; }}
      .segv-compare .delta-up {{ color:#d11f1f; }}
      .segv-compare .delta-down {{ color:#1e5dcc; }}
      .segv-compare .delta-flat {{ color:#111827; }}
      .segv-compare tr:last-child td {{ border-bottom:0; }}
      .segv-compare th:last-child, .segv-compare td:last-child {{ border-right:0; }}
      .segv-empty {{ padding:14px; border:1px solid #e5e7eb; border-radius:10px; background:#fff; color:#64748b; }}
    </style>
    <div class="segv-table-wrap">
      <table class="segv-compare">
        <thead>
          <tr>
            <th class="segv-fixed-head" rowspan="2">구분</th>
            {seg_header}
            <th class="segv-asis-head" colspan="3">AS-IS</th>
            <th class="segv-tobe-head" colspan="3">TO-BE</th>
            <th class="segv-delta-head" colspan="2">증감 · TO-BE − AS-IS</th>
          </tr>
          <tr>
            <th class="segv-asis-sub segv-sub-start">CTR</th><th class="segv-asis-sub">SPM</th><th class="segv-asis-sub">평균 발송모수</th>
            <th class="segv-tobe-sub segv-sub-start">CTR</th><th class="segv-tobe-sub">SPM</th><th class="segv-tobe-sub">평균 발송모수</th>
            <th class="segv-delta-sub segv-sub-start">CTR (%p)</th><th class="segv-delta-sub">SPM (원)</th>
          </tr>
        </thead>
        <tbody>{''.join(rows)}</tbody>
      </table>
    </div>
    """


def _segv_comparable_rows(compare_df: pd.DataFrame) -> pd.DataFrame:
    if compare_df is None or compare_df.empty:
        return pd.DataFrame()
    return compare_df[
        pd.to_numeric(compare_df["AS-IS 평균 발송모수"], errors="coerce").fillna(0).gt(0)
        & pd.to_numeric(compare_df["TO-BE 평균 발송모수"], errors="coerce").fillna(0).gt(0)
    ].copy()


def _segv_top_conclusion(asis_summary: dict, tobe_summary: dict, compare_df: pd.DataFrame) -> tuple[str, str, int, int]:
    ctr_pp = (tobe_summary["ctr"] - asis_summary["ctr"]) * 100
    spm_delta = tobe_summary["spm"] - asis_summary["spm"]
    order_delta = _segv_relative_delta(tobe_summary["orders_10k"], asis_summary["orders_10k"])
    valid = _segv_comparable_rows(compare_df)
    both_count = int(((pd.to_numeric(valid.get("CTR 증감(p)"), errors="coerce") > 0) &
                      (pd.to_numeric(valid.get("SPM 증감(원)"), errors="coerce") > 0)).sum()) if not valid.empty else 0
    total_count = int(len(valid))

    if ctr_pp > 0 and spm_delta > 0:
        lead = "TO-BE에서 CTR·SPM 동반 개선"
    elif ctr_pp > 0 or spm_delta > 0:
        lead = "TO-BE에서 핵심 효율지표가 혼조"
    else:
        lead = "TO-BE에서 CTR·SPM 모두 추가 점검 필요"
    order_text = f" / 주문건수·만건 {order_delta*100:+.1f}%" if order_delta is not None else ""
    line1 = f"{lead} · CTR {ctr_pp:+.1f}%p / SPM {spm_delta:+,.0f}원{order_text}"

    line2 = f"비교 가능 SEG {total_count}개 중 CTR·SPM 동반 개선 {both_count}개"
    if not valid.empty:
        ctr_base = pd.to_numeric(valid["AS-IS CTR(%)"], errors="coerce").replace(0, pd.NA)
        spm_base = pd.to_numeric(valid["AS-IS SPM(원)"], errors="coerce").replace(0, pd.NA)
        valid["_score"] = (
            pd.to_numeric(valid["CTR 증감(p)"], errors="coerce").div(ctr_base).fillna(0)
            + pd.to_numeric(valid["SPM 증감(원)"], errors="coerce").div(spm_base).fillna(0)
        )
        top = valid.sort_values("_score", ascending=False).head(2)
        labels = [f"{r['구분']} {r['SEG']}" for _, r in top.iterrows() if pd.notna(r.get("_score"))]
        if labels:
            line2 += " · 개선폭 상위 " + ", ".join(labels)
    return line1, line2, both_count, total_count


def _segv_metric_summary_values(asis_summary: dict, tobe_summary: dict, metric: str):
    meta = {
        "CTR": (asis_summary["ctr"] * 100, tobe_summary["ctr"] * 100, "pct"),
        "SPM": (asis_summary["spm"], tobe_summary["spm"], "won"),
        "주문금액/만건": (asis_summary["amount_10k"], tobe_summary["amount_10k"], "won"),
        "주문건수/만건": (asis_summary["orders_10k"], tobe_summary["orders_10k"], "count"),
    }
    a, b, kind = meta[metric]
    rel = _segv_relative_delta(b, a)
    if kind == "pct":
        a_text, b_text = f"{a:.1f}%", f"{b:.1f}%"
        delta_text = f"{b-a:+.1f}%p" + (f" / {rel*100:+.1f}%" if rel is not None else "")
    elif kind == "won":
        a_text, b_text = f"{a:,.0f}원", f"{b:,.0f}원"
        delta_text = f"{b-a:+,.0f}원" + (f" / {rel*100:+.1f}%" if rel is not None else "")
    else:
        a_text, b_text = f"{a:.1f}건", f"{b:.1f}건"
        delta_text = f"{b-a:+.1f}건" + (f" / {rel*100:+.1f}%" if rel is not None else "")
    return a_text, b_text, delta_text


def _segv_render_metric_summary(asis_summary: dict, tobe_summary: dict, metric: str):
    a_text, b_text, delta_text = _segv_metric_summary_values(asis_summary, tobe_summary, metric)
    c1, c2, c3 = st.columns(3)
    c1.metric("AS-IS 평균", a_text)
    c2.metric("TO-BE 평균", b_text)
    c3.metric("증감", delta_text)


def _segv_weekly(d: pd.DataFrame) -> pd.DataFrame:
    cols = ["주차시작", "주차", "CTR", "SPM", "주문금액/만건", "주문건수/만건", "발송모수"]
    if d is None or d.empty:
        return pd.DataFrame(columns=cols)
    w = d.copy()
    # 선택기간이 한 주 중간에서 AS-IS/TO-BE로 나뉘어도 같은 주차는 같은 x좌표를 쓰도록
    # 실제 데이터의 최소일이 아니라 '월요일 기준 달력 주차 시작일'로 고정합니다.
    w["_calendar_week_start"] = (
        pd.to_datetime(w["_date"], errors="coerce").dt.normalize()
        - pd.to_timedelta(pd.to_datetime(w["_date"], errors="coerce").dt.dayofweek, unit="D")
    )

    def _valid_week_label(value):
        s = str(value or "").strip()
        low = s.lower()
        if not s:
            return ""
        if re.search(r"undefined|null|nan|none|nat|<na>", low):
            return ""
        return s

    w["_week_label"] = w["_week"].map(_valid_week_label) if "_week" in w.columns else ""

    def _pick_week_label(series: pd.Series, week_start) -> str:
        labels = [str(v).strip() for v in series.tolist() if _valid_week_label(v)]
        if labels:
            # 같은 주차 안에서 중복 라벨이 있어도 첫 유효값 하나만 사용
            return labels[0]
        ts = pd.to_datetime(week_start, errors="coerce")
        return ts.strftime("%m/%d주") if pd.notna(ts) else ""

    grouped_rows = []
    for week_start, sub in w.groupby("_calendar_week_start", sort=True, dropna=True):
        sent = float(pd.to_numeric(sub["_sent"], errors="coerce").fillna(0).sum())
        success = float(pd.to_numeric(sub["_success"], errors="coerce").fillna(0).sum())
        clicks = float(pd.to_numeric(sub["_click"], errors="coerce").fillna(0).sum())
        orders = float(pd.to_numeric(sub["_orders"], errors="coerce").fillna(0).sum())
        amount = float(pd.to_numeric(sub["_amount"], errors="coerce").fillna(0).sum())
        grouped_rows.append({
            "주차시작": pd.to_datetime(week_start).normalize(),
            "주차": _pick_week_label(sub["_week_label"], week_start),
            "CTR": clicks / success if success else 0.0,
            "SPM": amount / sent if sent else 0.0,
            "주문금액/만건": amount / sent * 10_000 if sent else 0.0,
            "주문건수/만건": orders / sent * 10_000 if sent else 0.0,
            "발송모수": sent,
        })
    return pd.DataFrame(grouped_rows, columns=cols).sort_values("주차시작").reset_index(drop=True)


def _segv_metric_chart(asis_w: pd.DataFrame, tobe_w: pd.DataFrame, metric: str, tobe_start=None, compact: bool = False) -> go.Figure:
    meta = {
        "CTR": ("CTR", lambda s: s * 100, "%", ".1f"),
        "SPM": ("SPM", lambda s: s, "원", ",.0f"),
        "주문금액/만건": ("주문금액/만건", lambda s: s, "원", ",.0f"),
        "주문건수/만건": ("주문건수/만건", lambda s: s, "건", ".1f"),
    }
    title, transform, suffix, fmt = meta[metric]
    fig = go.Figure()

    def _point_text(v):
        try:
            v = float(v)
        except Exception:
            return ""
        if metric == "CTR":
            return f"{v:.1f}%"
        if metric == "SPM":
            return f"{v:,.0f}원"
        if metric == "주문금액/만건":
            return f"{v/10000:.1f}만원" if abs(v) >= 10000 else f"{v:,.0f}원"
        return f"{v:.1f}건"

    # AS-IS / TO-BE 기간 배경 분리
    if asis_w is not None and not asis_w.empty:
        a0 = pd.to_datetime(asis_w["주차시작"], errors="coerce").min()
        a1 = pd.to_datetime(asis_w["주차시작"], errors="coerce").max() + pd.Timedelta(days=6)
        if pd.notna(a0) and pd.notna(a1):
            fig.add_vrect(x0=a0, x1=a1, fillcolor="rgba(107,114,128,0.065)", line_width=0, layer="below")
    if tobe_w is not None and not tobe_w.empty:
        b0 = pd.to_datetime(tobe_w["주차시작"], errors="coerce").min()
        b1 = pd.to_datetime(tobe_w["주차시작"], errors="coerce").max() + pd.Timedelta(days=6)
        if pd.notna(b0) and pd.notna(b1):
            fig.add_vrect(x0=b0, x1=b1, fillcolor="rgba(91,63,212,0.055)", line_width=0, layer="below")

    for label, data, color in [("AS-IS", asis_w, "#737b87"), ("TO-BE", tobe_w, "#5b3fd4")]:
        if data is None or data.empty:
            continue
        y = transform(pd.to_numeric(data[metric], errors="coerce").fillna(0))
        week_series = data.get("주차", pd.Series([""] * len(data), index=data.index)).fillna("").astype(str).str.strip()
        bad_week = week_series.str.lower().str.contains(r"undefined|null|nan|none|nat|<na>", regex=True, na=False) | week_series.eq("")
        fallback_week = pd.to_datetime(data["주차시작"], errors="coerce").dt.strftime("%m/%d주")
        week_series = week_series.mask(bad_week, fallback_week)
        custom = [[str(v)] for v in week_series.tolist()]
        texts = [_point_text(v) for v in y.tolist()]
        fig.add_trace(go.Scatter(
            x=data["주차시작"], y=y, mode="lines+markers+text",
            name=label,
            line=dict(color=color, width=2.6), marker=dict(size=7 if compact else 8, color=color),
            text=texts, textposition="top center", textfont=dict(size=11, color=color),
            cliponaxis=False,
            customdata=custom,
            hovertemplate=f"<b>{label}</b><br>%{{customdata[0]}}<br>{metric}: <b>%{{y:{fmt}}}{suffix}</b><extra></extra>",
        ))

    combined = pd.concat([
        asis_w[["주차시작", "주차"]] if asis_w is not None and not asis_w.empty else pd.DataFrame(columns=["주차시작", "주차"]),
        tobe_w[["주차시작", "주차"]] if tobe_w is not None and not tobe_w.empty else pd.DataFrame(columns=["주차시작", "주차"]),
    ], ignore_index=True).dropna(subset=["주차시작"]).copy()
    if not combined.empty:
        combined["주차시작"] = pd.to_datetime(combined["주차시작"], errors="coerce").dt.normalize()
        combined["주차"] = combined["주차"].fillna("").astype(str).str.strip()
        bad = combined["주차"].str.lower().str.contains(r"undefined|null|nan|none|nat|<na>", regex=True, na=False) | combined["주차"].eq("")
        combined.loc[bad, "주차"] = combined.loc[bad, "주차시작"].dt.strftime("%m/%d주")
        # AS-IS/TO-BE가 같은 달력 주차를 공유해도 x축 tick은 딱 한 번만 생성합니다.
        # 두 기간의 실제 성과 포인트는 모두 유지하고, 축 라벨만 중복 제거합니다.
        combined = (
            combined.sort_values(["주차시작", "주차"], kind="stable")
            .drop_duplicates(subset=["주차시작"], keep="first")
            .sort_values("주차시작")
            .reset_index(drop=True)
        )

    start_ts = pd.to_datetime(tobe_start, errors="coerce")
    if pd.notna(start_ts):
        fig.add_vline(x=start_ts, line_dash="dot", line_color="#5b3fd4", line_width=1.4)

    fig.update_layout(
        # compact 모드에서는 title을 None으로 넘기지 않고 빈 문자열로 고정해
        # 브라우저에서 `undefined`가 제목처럼 표시되는 현상을 방지합니다.
        title=dict(
            text="" if compact else f"<b>{title}</b>",
            x=0.02, xanchor="left", font=dict(size=17, color="#111827"),
        ),
        height=285 if compact else 390,
        margin=dict(l=48 if compact else 50, r=16 if compact else 20, t=34 if compact else 70, b=76 if compact else 65),
        plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
        hovermode="closest", showlegend=False,
        xaxis=dict(title=None, gridcolor="#eef1f5", tickfont=dict(size=11, color="#1f2937"), automargin=True),
        yaxis=dict(title=None, gridcolor="#eef1f5", tickfont=dict(size=11, color="#1f2937"), automargin=True),
        font=dict(color="#111827", size=12),
    )
    if not combined.empty:
        fig.update_xaxes(
            tickmode="array", tickvals=combined["주차시작"], ticktext=combined["주차"],
            tickangle=-45, tickfont=dict(size=11, color="#1f2937"), automargin=True,
        )
    return fig


def _segv_target_metric_chart(
    asis_df: pd.DataFrame,
    tobe_df: pd.DataFrame,
    gender: str,
    age: str,
    metric: str,
    tobe_start=None,
) -> go.Figure:
    """선택 타겟의 SEG1~3 주차별 CTR/SPM 추이를 AS-IS와 TO-BE로 나눠 표시합니다."""
    metric_meta = {
        "CTR": (lambda s: s * 100, "%", ".2f"),
        "SPM": (lambda s: s, "원", ",.0f"),
    }
    transform, suffix, value_format = metric_meta[metric]
    colors = {"1": "#5b3fd4", "2": "#22a06b", "3": "#e07a3f"}
    fig = go.Figure()

    def _target_rows(source: pd.DataFrame) -> pd.DataFrame:
        if source is None or source.empty:
            return pd.DataFrame(columns=getattr(source, "columns", []))
        gender_values = source.get(
            "_gender", pd.Series("", index=source.index)
        ).fillna("").astype(str).str.strip()
        age_values = source.get(
            "_age", pd.Series("", index=source.index)
        ).fillna("").astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
        return source.loc[gender_values.eq(gender) & age_values.eq(age)].copy()

    asis_target = _target_rows(asis_df)
    tobe_target = _target_rows(tobe_df)
    asis_all_week = _segv_weekly(asis_target)
    tobe_all_week = _segv_weekly(tobe_target)

    # 기간 구분은 배경색과 TO-BE 시작선으로 유지하고, 선 색은 SEG 번호에 고정합니다.
    if not asis_all_week.empty:
        a0 = pd.to_datetime(asis_all_week["주차시작"], errors="coerce").min()
        a1 = pd.to_datetime(asis_all_week["주차시작"], errors="coerce").max() + pd.Timedelta(days=6)
        if pd.notna(a0) and pd.notna(a1):
            fig.add_vrect(x0=a0, x1=a1, fillcolor="rgba(107,114,128,0.065)", line_width=0, layer="below")
    if not tobe_all_week.empty:
        b0 = pd.to_datetime(tobe_all_week["주차시작"], errors="coerce").min()
        b1 = pd.to_datetime(tobe_all_week["주차시작"], errors="coerce").max() + pd.Timedelta(days=6)
        if pd.notna(b0) and pd.notna(b1):
            fig.add_vrect(x0=b0, x1=b1, fillcolor="rgba(91,63,212,0.055)", line_width=0, layer="below")

    tick_frames = []
    for seg in ["1", "2", "3"]:
        has_legend = False
        for period_label, target, dash in [
            ("AS-IS", asis_target, "dot"),
            ("TO-BE", tobe_target, "solid"),
        ]:
            if target.empty:
                continue
            seg_values = target.get(
                "_seg", pd.Series("", index=target.index)
            ).fillna("").astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
            weekly = _segv_weekly(target.loc[seg_values.eq(seg)].copy())
            if weekly.empty:
                continue
            tick_frames.append(weekly[["주차시작", "주차"]])
            y = transform(pd.to_numeric(weekly[metric], errors="coerce").fillna(0))
            week_labels = weekly["주차"].fillna("").astype(str).str.strip()
            bad = week_labels.str.lower().str.contains(
                r"undefined|null|nan|none|nat|<na>", regex=True, na=False
            ) | week_labels.eq("")
            week_labels = week_labels.mask(
                bad,
                pd.to_datetime(weekly["주차시작"], errors="coerce").dt.strftime("%m/%d주"),
            )
            fig.add_trace(go.Scatter(
                x=weekly["주차시작"],
                y=y,
                mode="lines+markers",
                name=f"SEG{seg}",
                legendgroup=f"SEG{seg}",
                showlegend=not has_legend,
                line=dict(color=colors[seg], width=2.6, dash=dash),
                marker=dict(size=7, color=colors[seg], line=dict(width=1, color="#ffffff")),
                customdata=[[period_label, str(label)] for label in week_labels.tolist()],
                hovertemplate=(
                    f"<b>SEG{seg} · %{{customdata[0]}}</b><br>"
                    f"%{{customdata[1]}}<br>{metric}: <b>%{{y:{value_format}}}{suffix}</b><extra></extra>"
                ),
            ))
            has_legend = True

    ticks = pd.concat(tick_frames, ignore_index=True) if tick_frames else pd.DataFrame(columns=["주차시작", "주차"])
    if not ticks.empty:
        ticks["주차시작"] = pd.to_datetime(ticks["주차시작"], errors="coerce").dt.normalize()
        ticks = ticks.dropna(subset=["주차시작"])
        ticks["주차"] = ticks["주차"].fillna("").astype(str).str.strip()
        bad = ticks["주차"].str.lower().str.contains(
            r"undefined|null|nan|none|nat|<na>", regex=True, na=False
        ) | ticks["주차"].eq("")
        ticks.loc[bad, "주차"] = ticks.loc[bad, "주차시작"].dt.strftime("%m/%d주")
        ticks = (
            ticks.sort_values(["주차시작", "주차"], kind="stable")
            .drop_duplicates(subset=["주차시작"], keep="first")
            .sort_values("주차시작")
        )

    start_ts = pd.to_datetime(tobe_start, errors="coerce")
    if pd.notna(start_ts):
        fig.add_vline(x=start_ts, line_dash="dot", line_color="#5b3fd4", line_width=1.4)

    fig.update_layout(
        title=dict(text=f"<b>{metric} 추이</b>", x=0.02, xanchor="left", font=dict(size=17, color="#111827")),
        height=390,
        margin=dict(l=52, r=18, t=68, b=78),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        hovermode="closest",
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
            font=dict(size=12, color="#374151"),
        ),
        xaxis=dict(title=None, gridcolor="#eef1f5", tickfont=dict(size=11, color="#1f2937"), automargin=True),
        yaxis=dict(title=None, gridcolor="#eef1f5", tickfont=dict(size=11, color="#1f2937"), automargin=True),
        font=dict(color="#111827", size=12),
    )
    if not ticks.empty:
        fig.update_xaxes(
            tickmode="array",
            tickvals=ticks["주차시작"],
            ticktext=ticks["주차"],
            tickangle=-45,
            tickfont=dict(size=11, color="#1f2937"),
            automargin=True,
        )
    if metric == "CTR":
        fig.update_yaxes(ticksuffix="%")
    else:
        fig.update_yaxes(ticksuffix="원", separatethousands=True)
    return fig

def _segv_position_chart(group_df: pd.DataFrame, overall_ctr: float, overall_spm: float, title: str,
                         x_range=None, y_range=None) -> go.Figure:
    colors = {"1": "#5b3fd4", "2": "#22a06b", "3": "#9ca3af"}
    fig = go.Figure()
    if group_df is not None and not group_df.empty:
        for _, row in group_df.iterrows():
            seg = clean_identifier_value(row.get("SEG", ""))
            fig.add_trace(go.Scatter(
                x=[float(row.get("CTR", 0)) * 100],
                y=[float(row.get("SPM", 0))],
                mode="markers+text",
                text=[f"SEG{seg}"], textposition="middle right",
                marker=dict(size=11, color=colors.get(seg, "#64748b"), line=dict(width=1, color="#ffffff")),
                name=f"SEG{seg}", showlegend=False,
                customdata=[[float(row.get("발송모수", 0)), float(row.get("주문건수", 0)), float(row.get("주문금액", 0))]],
                hovertemplate=(
                    f"SEG{seg}<br>CTR: %{{x:.2f}}%<br>SPM: %{{y:,.0f}}원"
                    "<br>발송모수: %{customdata[0]:,.0f}건"
                    "<br>주문건수: %{customdata[1]:,.0f}건"
                    "<br>주문금액: %{customdata[2]:,.0f}원<extra></extra>"
                ),
            ))
    fig.add_vline(x=float(overall_ctr or 0) * 100, line_dash="dot", line_color="#9ca3af", line_width=1)
    fig.add_hline(y=float(overall_spm or 0), line_dash="dot", line_color="#9ca3af", line_width=1)
    fig.update_layout(
        title=dict(text=title, x=0.5, xanchor="center", font=dict(size=15)),
        height=315, margin=dict(l=42, r=20, t=46, b=42),
        plot_bgcolor="#ffffff", paper_bgcolor="#ffffff", font=dict(color="#111827"),
        xaxis=dict(title="CTR (%)", gridcolor="#f0f2f5", range=x_range),
        yaxis=dict(title="SPM (원)", gridcolor="#f0f2f5", range=y_range),
        hovermode="closest",
    )
    return fig



def _segv_position_compare_chart(
    asis_group: pd.DataFrame,
    tobe_group: pd.DataFrame,
    overall_ctr: float,
    overall_spm: float,
    title: str,
    x_range=None,
    y_range=None,
) -> go.Figure:
    """AS-IS 빈 원 → TO-BE 채운 원 이동과 양쪽 수치를 한 줄 라벨로 표시합니다."""
    colors = {"1": "#5b3fd4", "2": "#168a5b", "3": "#d97706"}
    # SEG별 세로 오프셋을 달리해 라벨끼리 겹침을 줄임
    y_shift = {"1": 24, "2": 0, "3": -24}
    fig = go.Figure()

    a_map = {clean_identifier_value(r.get("SEG", "")): r for _, r in asis_group.iterrows()} if asis_group is not None and not asis_group.empty else {}
    b_map = {clean_identifier_value(r.get("SEG", "")): r for _, r in tobe_group.iterrows()} if tobe_group is not None and not tobe_group.empty else {}

    for seg in ["1", "2", "3"]:
        a = a_map.get(seg)
        b = b_map.get(seg)
        color = colors[seg]
        ax = ay = bx = by = None

        if a is not None:
            ax = float(a.get("CTR", 0) or 0) * 100
            ay = float(a.get("SPM", 0) or 0)
            fig.add_trace(go.Scatter(
                x=[ax], y=[ay], mode="markers",
                marker=dict(size=13, symbol="circle-open", color=color, line=dict(width=2.6, color=color)),
                name=f"SEG{seg} AS-IS", showlegend=False,
                customdata=[[float(a.get("발송모수", 0) or 0), float(a.get("주문금액", 0) or 0)]],
                hovertemplate=(
                    f"<b>SEG{seg} AS-IS</b><br>CTR: <b>%{{x:.1f}}%</b><br>SPM: <b>%{{y:,.0f}}원</b>"
                    "<br>발송모수: %{customdata[0]:,.0f}건<br>주문금액: %{customdata[1]:,.0f}원<extra></extra>"
                ),
            ))
            fig.add_annotation(
                x=ax, y=ay, text=f"<b>SEG{seg} {ax:.1f}% · {ay:,.0f}원</b>",
                showarrow=False, xshift=-10, yshift=y_shift[seg], xanchor="right",
                font=dict(size=12, color=color), bgcolor="rgba(255,255,255,0.86)", borderpad=2,
            )

        if b is not None:
            bx = float(b.get("CTR", 0) or 0) * 100
            by = float(b.get("SPM", 0) or 0)
            fig.add_trace(go.Scatter(
                x=[bx], y=[by], mode="markers",
                marker=dict(size=15, symbol="circle", color=color, line=dict(width=1.8, color="#ffffff")),
                name=f"SEG{seg} TO-BE", showlegend=False,
                customdata=[[float(b.get("발송모수", 0) or 0), float(b.get("주문금액", 0) or 0)]],
                hovertemplate=(
                    f"<b>SEG{seg} TO-BE</b><br>CTR: <b>%{{x:.1f}}%</b><br>SPM: <b>%{{y:,.0f}}원</b>"
                    "<br>발송모수: %{customdata[0]:,.0f}건<br>주문금액: %{customdata[1]:,.0f}원<extra></extra>"
                ),
            ))
            fig.add_annotation(
                x=bx, y=by, text=f"<b>SEG{seg} {bx:.1f}% · {by:,.0f}원</b>",
                showarrow=False, xshift=10, yshift=y_shift[seg], xanchor="left",
                font=dict(size=12, color="#111827"), bgcolor="rgba(255,255,255,0.90)", borderpad=2,
            )

        if a is not None and b is not None and (abs(ax - bx) > 1e-9 or abs(ay - by) > 1e-9):
            fig.add_annotation(
                x=bx, y=by, ax=ax, ay=ay,
                xref="x", yref="y", axref="x", ayref="y",
                text="", showarrow=True, arrowhead=2, arrowsize=1.0,
                arrowwidth=2.2, arrowcolor=color, opacity=0.9,
            )

    if x_range and y_range:
        fig.add_shape(
            type="rect", x0=float(overall_ctr or 0) * 100, x1=x_range[1],
            y0=float(overall_spm or 0), y1=y_range[1],
            fillcolor="rgba(91,63,212,0.055)", line=dict(width=0), layer="below",
        )
    fig.add_vline(x=float(overall_ctr or 0) * 100, line_dash="dot", line_color="#7c8798", line_width=1.2)
    fig.add_hline(y=float(overall_spm or 0), line_dash="dot", line_color="#7c8798", line_width=1.2)
    fig.update_layout(
        title=dict(text=f"<b>{title}</b>", x=0.5, xanchor="center", font=dict(size=17, color="#111827")),
        height=325, margin=dict(l=54, r=54, t=54, b=52),
        plot_bgcolor="#ffffff", paper_bgcolor="#ffffff", font=dict(color="#111827", size=12),
        xaxis=dict(title=dict(text="<b>CTR (%)</b>", font=dict(size=13, color="#111827")), gridcolor="#e8ecf2", range=x_range,
                   tickfont=dict(size=12, color="#111827"), tickformat=".1f", automargin=True, zeroline=False),
        yaxis=dict(title=dict(text="<b>SPM (원)</b>", font=dict(size=13, color="#111827")), gridcolor="#e8ecf2", range=y_range,
                   tickfont=dict(size=12, color="#111827"), automargin=True, zeroline=False),
        hovermode="closest",
    )
    return fig

def _segv_relative_delta(cur: float, prev: float):
    if not prev:
        return None
    return (cur - prev) / abs(prev)


def _segv_insights(asis_summary: dict, tobe_summary: dict, compare_df: pd.DataFrame, controls: list[str]) -> list[str]:
    lines = []
    ctr_pp = (tobe_summary["ctr"] - asis_summary["ctr"]) * 100
    spm_delta = tobe_summary["spm"] - asis_summary["spm"]
    a10 = _segv_relative_delta(tobe_summary["amount_10k"], asis_summary["amount_10k"])
    o10 = _segv_relative_delta(tobe_summary["orders_10k"], asis_summary["orders_10k"])
    lines.append(
        f"• 전체 효과 : CTR {ctr_pp:+.2f}%p / SPM {spm_delta:+,.0f}원 / "
        f"주문금액·만건 {(a10*100):+.1f}% / 주문건수·만건 {(o10*100):+.1f}%"
        if a10 is not None and o10 is not None else
        f"• 전체 효과 : CTR {ctr_pp:+.2f}%p / SPM {spm_delta:+,.0f}원"
    )
    valid = compare_df[
        pd.to_numeric(compare_df["AS-IS 평균 발송모수"], errors="coerce").fillna(0).gt(0)
        & pd.to_numeric(compare_df["TO-BE 평균 발송모수"], errors="coerce").fillna(0).gt(0)
    ].copy()
    if not valid.empty:
        # 서로 단위가 다른 CTR %p와 SPM 원값을 직접 더하지 않고, 각 AS-IS 대비 상대 개선률로 점수화
        ctr_base = pd.to_numeric(valid["AS-IS CTR(%)"], errors="coerce").replace(0, pd.NA)
        spm_base = pd.to_numeric(valid["AS-IS SPM(원)"], errors="coerce").replace(0, pd.NA)
        valid["_score"] = (
            pd.to_numeric(valid["CTR 증감(p)"], errors="coerce").div(ctr_base).fillna(0)
            + pd.to_numeric(valid["SPM 증감(원)"], errors="coerce").div(spm_base).fillna(0)
        )
        best = valid.sort_values("_score", ascending=False).iloc[0]
        worst = valid.sort_values("_score", ascending=True).iloc[0]
        lines.append(
            f"• 개선 우수 : {best['구분']} {best['SEG']} → CTR {best['CTR 증감(p)']:+.2f}%p / SPM {best['SPM 증감(원)']:+,.0f}원"
        )
        if float(worst["_score"]) < 0:
            lines.append(
                f"• 추가 점검 : {worst['구분']} {worst['SEG']} → CTR {worst['CTR 증감(p)']:+.2f}%p / SPM {worst['SPM 증감(원)']:+,.0f}원"
            )
        else:
            both = int(((valid["CTR 증감(p)"] > 0) & (valid["SPM 증감(원)"] > 0)).sum())
            lines.append(f"• 동반 개선 : 비교 가능한 {len(valid)}개 SEG 중 CTR·SPM이 함께 개선된 SEG {both}개")
    if controls:
        lines.append("• 비교 통제 : " + " / ".join(controls))
    return lines[:4]


# ── 월간실적 전용 최신 로직 (기존 다른 메뉴 공통 함수 영향 없음) ──
def _monthly_channel_hints(df: pd.DataFrame) -> pd.Series:
    """월간실적용 채널 힌트: 상품 RAW의 단순 `유형` 열도 확인합니다.

    확인 가능한 RCS/MMS 표기가 없는 데이터는 아직 MMS로 결정하지 않고
    발송 RAW와 연결할 수 있도록 빈 문자열로 남깁니다.
    """
    if df is None or df.empty:
        return pd.Series(dtype="object", index=df.index if isinstance(df, pd.DataFrame) else None)

    def _channel(value) -> str:
        if pd.isna(value):
            return ""
        raw = str(value).strip()
        upper = raw.upper()
        is_rcs = "RCS" in upper or "CAROUSEL" in upper or "캐러셀" in raw
        is_mms = "MMS" in upper or "멀티미디어" in raw
        if is_rcs and is_mms:
            return ""  # 유형 안내문처럼 두 채널이 함께 표기된 경우는 판단하지 않습니다.
        return "RCS" if is_rcs else ("MMS" if is_mms else "")

    detected = pd.Series("", index=df.index, dtype="object")
    # 상품 RAW는 `유형`으로 발송 채널을 표시하기도 합니다.
    explicit_cols = [
        "발송방식", "발송 방식", "발송채널", "발송 채널", "채널",
        "발송유형", "발송 유형", "메시지유형", "메시지 유형",
        "메시지타입", "메시지 타입", "발송타입", "발송 타입",
        "발송구분", "발송 구분", "발송형태", "발송 형태", "유형",
    ]
    for col in explicit_cols:
        if col in df.columns:
            hint = df[col].map(_channel)
            mask = detected.eq("") & hint.ne("")
            detected.loc[mask] = hint.loc[mask]

    # 소재/캠페인명에 RCS 또는 캐러셀 표기만 있는 경우도 잡습니다.
    for col in ["캠페인명", "캠페인", "소재", "소재명", "메시지명", "발송명"]:
        if col in df.columns:
            hint = df[col].map(_channel)
            mask = detected.eq("") & hint.ne("")
            detected.loc[mask] = hint.loc[mask]
    return detected

def _monthly_product_channels(product_rows: pd.DataFrame, send_rows: pd.DataFrame | None) -> pd.Series:
    """상품 자체 유형을 우선하고, 미표기 행은 실제 발송 RAW로 채널을 복원합니다.

    조인 우선순위: 날짜·시간·소재 → 날짜·시간·캠페인 → 날짜·시간.
    MMS/RCS가 섞인 회차는 유일하게 일치할 때만 분류해 오분류를 막습니다.
    """
    assigned = _monthly_channel_hints(product_rows)
    if send_rows is None or send_rows.empty or product_rows.empty:
        return assigned.replace("", "MMS")

    reference = send_rows.copy()
    reference["_monthly_channel"] = _monthly_channel_hints(reference)
    reference.loc[reference["_monthly_channel"].eq(""), "_monthly_channel"] = (
        _monthly_send_type_series(reference).loc[reference["_monthly_channel"].eq("")]
    )
    reference["_monthly_date_key"] = pd.to_datetime(reference.get("_date"), errors="coerce").dt.strftime("%Y-%m-%d").fillna("")
    reference["_monthly_time_key"] = (
        reference["시간대"].map(_v4482_time_key) if "시간대" in reference.columns
        else pd.Series("", index=reference.index)
    )
    products_key = product_rows.copy()
    products_key["_monthly_date_key"] = pd.to_datetime(products_key.get("_date"), errors="coerce").dt.strftime("%Y-%m-%d").fillna("")
    products_key["_monthly_time_key"] = (
        products_key["시간대"].map(_v4482_time_key) if "시간대" in products_key.columns
        else pd.Series("", index=products_key.index)
    )

    def _apply_unique_mapping(keys: list[str], raw_col: str | None = None, ref_col: str | None = None):
        nonlocal assigned
        src = reference.copy()
        dest = products_key.copy()
        if raw_col and ref_col:
            src["_monthly_extra_key"] = src[ref_col].fillna("").astype(str).str.strip().str.casefold()
            dest["_monthly_extra_key"] = dest[raw_col].fillna("").astype(str).str.strip().str.casefold()
            keys = keys + ["_monthly_extra_key"]
        src = src[src["_monthly_date_key"].ne("") & src["_monthly_time_key"].ne("")]
        dest_valid = dest["_monthly_date_key"].ne("") & dest["_monthly_time_key"].ne("")
        if "_monthly_extra_key" in keys:
            src = src[src["_monthly_extra_key"].ne("")]
            dest_valid &= dest["_monthly_extra_key"].ne("")
        if src.empty:
            return
        group = src.groupby(keys, dropna=False)["_monthly_channel"]
        single = group.agg(lambda v: v.iloc[0] if v.nunique() == 1 else "")
        lookups = pd.MultiIndex.from_frame(dest[keys])
        found = pd.Series(single.reindex(lookups).to_numpy(), index=dest.index).fillna("")
        mask = assigned.eq("") & dest_valid & found.ne("")
        assigned.loc[mask] = found.loc[mask]

    keys = ["_monthly_date_key", "_monthly_time_key"]
    for name_group in (["소재", "소재명"], ["캠페인명", "캠페인"]):
        pcol = next((x for x in name_group if x in products_key.columns), None)
        scol = next((x for x in name_group if x in reference.columns), None)
        if pcol and scol:
            _apply_unique_mapping(keys, pcol, scol)
    _apply_unique_mapping(keys)
    # 양 채널이 같은 날짜·시간에 있고 상품 자체에도 구분 정보가 없으면
    # RCS 주문금액을 임의로 생성하지 않도록 기존 MMS 기본값을 유지합니다.
    return assigned.replace("", "MMS")

def _monthly_clean_product_name(value) -> str:
    """월간 리포트 표시용 상품명에서 앞쪽 운영용 M 태그와 대괄호 문자를 정리합니다.

    - [M] 햇반 / M 햇반 / Ｍ 햇반 / M햇반 -> 햇반
    - [AHC/본사] 마스크 -> AHC/본사 마스크
    - MCM/MLB처럼 실제 영문 상품·브랜드명은 유지
    """
    if pd.isna(value):
        return ""
    text = str(value)
    # 복사/RAW에서 섞일 수 있는 zero-width 문자를 먼저 제거합니다.
    text = re.sub(r"[\u200b-\u200d\ufeff]", "", text).strip()

    # 상품명 맨 앞의 운영 태그를 반복 제거합니다.
    # 괄호형 [M]/[Ｍ]은 항상 제거하고, 단독 M/Ｍ은 공백·구분자·한글 앞에서만 제거합니다.
    # 따라서 MCM, MLB 같은 실제 영문 브랜드명은 유지됩니다.
    while True:
        cleaned = re.sub(
            r"(?i)^\s*(?:"
            r"\[\s*[MＭ]\s*\]"
            r"|[MＭ](?=(?:\s|[-_:·|/]|[가-힣]))"
            r")\s*[-_:·|/]*\s*",
            "",
            text,
            count=1,
        )
        if cleaned == text:
            break
        text = cleaned

    # 그 외 [브랜드/본사] 표기는 내용은 남기고 대괄호 문자만 제거합니다.
    text = text.replace("[", "").replace("]", "")
    text = re.sub(r"\s{2,}", " ", text).strip()
    return text

def _monthly_clean_product_names(df: pd.DataFrame | None) -> pd.DataFrame:
    if df is None:
        return pd.DataFrame()
    out = df.copy()
    if "상품명" in out.columns:
        out["상품명"] = out["상품명"].map(_monthly_clean_product_name)
    return out

def _monthly_send_product_count(send_rows: pd.DataFrame, product_rows: pd.DataFrame | None = None) -> int:
    """날짜·시간대·채널별 상품수 max를 1회 편성수로 보고 기간 합계를 반환합니다.

    발송 데이터에 상품수 값이 없을 때만 상품 RAW 행 수를 보조값으로 사용합니다.
    """
    if send_rows is not None and not send_rows.empty:
        graph_rows = _monthly_graph_aggregate(send_rows)
        if graph_rows is not None and not graph_rows.empty and "상품수" in graph_rows.columns:
            counts = pd.to_numeric(graph_rows["상품수"], errors="coerce").fillna(0)
            if float(counts.sum()) > 0:
                return int(round(float(counts.sum())))
    return int(len(product_rows)) if product_rows is not None else 0

def _monthly_hoverlabel_style() -> dict:
    """월간 리포트 Plotly hover 공통 스타일: 검은 배경·흰 글씨·고정폭 글꼴."""
    return dict(
        bgcolor="#111827",
        bordercolor="#111827",
        font=dict(
            color="#ffffff",
            family='"Noto Sans Mono CJK KR", "D2Coding", "Consolas", "Menlo", monospace',
            size=13,
        ),
        align="left",
        namelength=-1,
    )

def _monthly_apply_hover_style(fig: go.Figure) -> go.Figure:
    fig.update_layout(hoverlabel=_monthly_hoverlabel_style(), hovermode="closest")
    return fig

def _monthly_send_type_series(df: pd.DataFrame) -> pd.Series:
    """주간 그래프에서 MMS/RCS 색상을 구분하기 위한 발송유형을 반환합니다."""
    if df is None or df.empty:
        return pd.Series(dtype="object")
    # 월간 상세에서 RAW의 `유형`과 발송 정보로 확인한 확정 채널을 우선합니다.
    if "_monthly_send_channel" in df.columns:
        confirmed = df["_monthly_send_channel"].fillna("").astype(str).str.upper().str.strip()
        if confirmed.isin(["MMS", "RCS"]).all():
            return confirmed

    def _normalize(value) -> str:
        raw = str(value or "").strip()
        upper = raw.upper()
        if "RCS" in upper or "CAROUSEL" in upper or "캐러셀" in raw:
            return "RCS"
        if "MMS" in upper or "멀티미디어" in raw:
            return "MMS"
        return ""

    channel_col = first_col(df, [
        "발송방식", "발송 방식", "발송채널", "발송 채널", "채널",
        "발송유형", "발송 유형", "메시지유형", "메시지 유형",
        "메시지타입", "메시지 타입", "발송타입", "발송 타입",
    ])
    channel = (
        df[channel_col].map(_normalize)
        if channel_col else pd.Series("", index=df.index, dtype="object")
    )
    text_cols = [
        col for col in ["캠페인명", "캠페인", "소재", "소재명", "메시지명", "발송명"]
        if col in df.columns
    ]
    if text_cols:
        fallback = df[text_cols].fillna("").astype(str).agg(" ".join, axis=1).map(_normalize)
        blank = channel.eq("")
        channel.loc[blank] = fallback.loc[blank]
    return channel.replace("", "MMS")

def _monthly_graph_aggregate(sw: pd.DataFrame) -> pd.DataFrame:
    """v1/v2 분할행을 같은 발송일·요일·시간대·발송유형 단위로 합산합니다."""
    if sw is None or sw.empty:
        return pd.DataFrame()

    d = sw.copy()
    d["_graph_date"] = pd.to_datetime(d.get("_date"), errors="coerce").dt.normalize()
    d["_graph_time"] = (
        d["시간대"].map(_v4482_time_key)
        if "시간대" in d.columns else ""
    )
    if "요일" in d.columns:
        d["_graph_weekday"] = d["요일"].fillna("").astype(str).str.strip()
    else:
        weekday_map = {0: "월", 1: "화", 2: "수", 3: "목", 4: "금", 5: "토", 6: "일"}
        d["_graph_weekday"] = d["_graph_date"].dt.dayofweek.map(weekday_map)
    d["_graph_channel"] = _monthly_send_type_series(d)
    material_col = first_col(d, ["소재", "소재명"])
    d["_graph_material"] = (
        d[material_col].fillna("").astype(str).str.strip() if material_col else ""
    )

    send_col = first_col(d, ["발송 성공 건수", "총 발송 건수"])
    click_all_col = first_col(d, ["클릭 수", "클릭 수(uniq)"])
    click_uniq_col = first_col(d, ["클릭 수(uniq)", "클릭 수"])
    numeric_sources = {
        "_graph_send": send_col,
        "_graph_click_all": click_all_col,
        "_graph_click_uniq": click_uniq_col,
        "주문금액": "주문금액" if "주문금액" in d.columns else None,
        "주문건수": "주문건수" if "주문건수" in d.columns else None,
        "주문수량": "주문수량" if "주문수량" in d.columns else None,
        "상품수": "상품수" if "상품수" in d.columns else None,
    }
    for target, source in numeric_sources.items():
        d[target] = (
            pd.to_numeric(d[source], errors="coerce").fillna(0)
            if source else 0.0
        )

    base_keys = ["_graph_date", "_graph_weekday", "_graph_time", "_graph_channel"]
    # 같은 소재의 v1/v2는 실적·클릭은 합산하고 상품수는 한 번만 반영합니다.
    by_material = d.groupby(base_keys + ["_graph_material"], as_index=False, dropna=False).agg(
        _graph_send=("_graph_send", "sum"),
        _graph_click_all=("_graph_click_all", "sum"),
        _graph_click_uniq=("_graph_click_uniq", "sum"),
        주문금액=("주문금액", "sum"),
        주문건수=("주문건수", "sum"),
        주문수량=("주문수량", "sum"),
        상품수=("상품수", "max"),
    )
    grouped = by_material.groupby(base_keys, as_index=False, dropna=False).agg(
        _graph_send=("_graph_send", "sum"),
        _graph_click_all=("_graph_click_all", "sum"),
        _graph_click_uniq=("_graph_click_uniq", "sum"),
        주문금액=("주문금액", "sum"),
        주문건수=("주문건수", "sum"),
        주문수량=("주문수량", "sum"),
        # 소재명이 다르거나 V1/V2의 상품수가 달라도 같은 날짜·시간대는 큰 값 한 번만 반영합니다.
        상품수=("상품수", "max"),
    )
    grouped["요일"] = grouped["_graph_weekday"]
    grouped["시간대"] = grouped["_graph_time"]
    grouped["_date"] = grouped["_graph_date"]
    grouped["클릭 수"] = grouped["_graph_click_all"]
    grouped["클릭 수(uniq)"] = grouped["_graph_click_uniq"]
    grouped["반응율"] = safe_div(grouped["_graph_click_all"], grouped["_graph_send"])
    grouped["반응율(uniq)"] = safe_div(grouped["_graph_click_uniq"], grouped["_graph_send"])
    grouped = grouped.sort_values(
        ["_graph_date", "_graph_time", "_graph_channel"], kind="stable"
    ).reset_index(drop=True)
    return grouped

def _monthly_send_run_key_series(df: pd.DataFrame) -> pd.Series:
    """모든 메뉴에서 공통으로 사용하는 실제 발송 회차 키입니다.

    같은 날짜·시간대라도 MMS와 RCS는 서로 다른 발송으로 계산합니다.
    기준: 날짜 + 시간대 + 발송유형(MMS/RCS)
    날짜 또는 시간대가 없는 예외 행은 서로 합치지 않아 임의 과소 집계를 막습니다.
    """
    if df is None or df.empty:
        return pd.Series(dtype="object")

    date_col = first_col(df, ["_date", "발송일", "발송일자", "일자", "날짜"])
    time_col = first_col(df, ["시간대", "_time", "발송시간", "시간"])
    dates = (
        pd.to_datetime(df[date_col], errors="coerce").dt.normalize()
        if date_col else pd.Series(pd.NaT, index=df.index)
    )
    times = (
        df[time_col].map(_v4482_time_key)
        if time_col else pd.Series("", index=df.index, dtype="object")
    )
    channels = _monthly_send_type_series(df).reindex(df.index).fillna("MMS")
    valid = dates.notna() & times.ne("")
    keys = pd.Series(index=df.index, dtype="object")
    keys.loc[valid] = (
        dates.loc[valid].dt.strftime("%Y-%m-%d")
        + "|" + times.loc[valid].astype(str)
        + "|" + channels.loc[valid].astype(str)
    )
    fallback_positions = pd.Series(range(len(df)), index=df.index).astype(str)
    keys.loc[~valid] = "ROW|" + fallback_positions.loc[~valid]
    return keys

def _monthly_unique_send_count(df: pd.DataFrame) -> int:
    """월간실적 전용: 날짜·시간대·발송유형 기준 고유 발송 횟수."""
    if df is None or df.empty:
        return 0
    return int(_monthly_send_run_key_series(df).nunique(dropna=True))

def _monthly_period_rows(df: pd.DataFrame, year: int, month: int) -> pd.DataFrame:
    """원본 주차 표기와 무관하게 실제 발송일로 선택 월 데이터를 반환합니다."""
    if df is None or df.empty or "_date" not in df.columns:
        return pd.DataFrame(columns=df.columns if isinstance(df, pd.DataFrame) else [])
    dates = pd.to_datetime(df["_date"], errors="coerce")
    return df.loc[dates.dt.year.eq(int(year)) & dates.dt.month.eq(int(month))].copy()


def _date_range_rows(df: pd.DataFrame, start_date, end_date) -> pd.DataFrame:
    """실제 발송일 기준으로 시작일~종료일(포함) 데이터를 반환합니다."""
    if df is None or df.empty or "_date" not in df.columns:
        return pd.DataFrame(columns=df.columns if isinstance(df, pd.DataFrame) else [])
    start_ts = pd.Timestamp(start_date).normalize()
    end_ts = pd.Timestamp(end_date).normalize()
    dates = pd.to_datetime(df["_date"], errors="coerce").dt.normalize()
    return df.loc[dates.notna() & dates.between(start_ts, end_ts, inclusive="both")].copy()


def _monthly_previous_aligned_range(start_date, end_date) -> tuple[pd.Timestamp, pd.Timestamp]:
    """선택 기간이 걸친 월 수만큼 이전으로 이동해 동일 일자 구간을 비교합니다."""
    start_ts = pd.Timestamp(start_date).normalize()
    end_ts = pd.Timestamp(end_date).normalize()
    month_span = max(
        1,
        (end_ts.year - start_ts.year) * 12 + (end_ts.month - start_ts.month) + 1,
    )
    return (
        (start_ts - pd.DateOffset(months=month_span)).normalize(),
        (end_ts - pd.DateOffset(months=month_span)).normalize(),
    )


def _monthly_filter_send_type(
    df: pd.DataFrame, send_type: str, reference_sends: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """월간실적 상품/소재 발송유형 필터: 상품에는 발송 RAW를 보조로 활용합니다."""
    if df is None or df.empty:
        return pd.DataFrame(columns=df.columns if isinstance(df, pd.DataFrame) else [])
    if reference_sends is not None:
        channels = _monthly_product_channels(df, reference_sends)
    else:
        channels = _monthly_channel_hints(df).replace("", "MMS")
    if send_type not in {"MMS", "RCS"}:
        result = df.copy()
    else:
        result = df.loc[channels.eq(send_type)].copy()
    # 발송 RAW를 필터링한 경우 차트/hover의 분류도 같은 판별값을 사용합니다.
    if reference_sends is None:
        result["_monthly_send_channel"] = channels.reindex(result.index)
    return result


def _monthly_week_start_series(df: pd.DataFrame) -> pd.Series:
    """발송일이 속한 주의 월요일을 반환합니다."""
    if df is None or df.empty or "_date" not in df.columns:
        return pd.Series(dtype="datetime64[ns]")
    dates = pd.to_datetime(df["_date"], errors="coerce").dt.normalize()
    return dates - pd.to_timedelta(dates.dt.dayofweek, unit="D")


def _monthly_week_label_series(df: pd.DataFrame) -> pd.Series:
    """주 시작일을 1005주차 형태로 표시합니다."""
    week_start = _monthly_week_start_series(df)
    return week_start.dt.strftime("%m%d") + "주차"


def _monthly_previous_period(year: int, month: int) -> tuple[int, int]:
    current = pd.Timestamp(year=int(year), month=int(month), day=1)
    previous = current - pd.offsets.MonthBegin(1)
    return int(previous.year), int(previous.month)


def _monthly_summary_metrics(product_rows: pd.DataFrame, send_rows: pd.DataFrame) -> dict:
    send_col = first_col(send_rows, ["발송 성공 건수", "총 발송 건수"])
    click_col = first_col(send_rows, ["클릭 수(uniq)", "클릭 수"])

    def _sum(frame: pd.DataFrame, column: str | None) -> float:
        if frame is None or frame.empty or not column or column not in frame.columns:
            return 0.0
        return float(pd.to_numeric(frame[column], errors="coerce").fillna(0).sum())

    sent = _sum(send_rows, send_col)
    clicks = _sum(send_rows, click_col)
    orders = _sum(send_rows, "주문건수")
    amount = _sum(send_rows, "주문금액")
    return {
        "발송횟수": _monthly_unique_send_count(send_rows),
        "상품수": _monthly_send_product_count(send_rows, product_rows),
        "발송건수": sent,
        "클릭수": clicks,
        "주문건수": orders,
        "주문금액": amount,
        "CTR": (clicks / sent) if sent else 0.0,
        "CVR": (orders / clicks) if clicks else 0.0,
        "객단가": (amount / orders) if orders else 0.0,
        "SPM": (amount / sent) if sent else 0.0,
    }


def _monthly_target_metrics(send_rows: pd.DataFrame) -> list[dict]:
    """월간 4개 타겟의 CTR·SPM·주문금액을 반환합니다."""
    targets = [("남성", "3040"), ("남성", "5060"), ("여성", "3040"), ("여성", "5060")]
    if send_rows is None or send_rows.empty or not {"성별", "연령"}.issubset(send_rows.columns):
        return [{"label": f"{g} {a}", "ctr": None, "spm": None, "amount": 0.0} for g, a in targets]
    send_col = first_col(send_rows, ["발송 성공 건수", "총 발송 건수"])
    click_col = first_col(send_rows, ["클릭 수(uniq)", "클릭 수"])
    if not send_col or not click_col:
        return [{"label": f"{g} {a}", "ctr": None, "spm": None, "amount": 0.0} for g, a in targets]

    work = send_rows.copy()
    work["_monthly_gender"] = (
        work["성별"].fillna("").astype(str).str.strip()
        .replace({"남자": "남성", "남": "남성", "여자": "여성", "여": "여성"})
    )
    work["_monthly_age"] = work["연령"].map(clean_identifier_value)
    result = []
    for gender, age in targets:
        rows = work[work["_monthly_gender"].eq(gender) & work["_monthly_age"].eq(age)]
        sent = float(pd.to_numeric(rows[send_col], errors="coerce").fillna(0).sum())
        clicks = float(pd.to_numeric(rows[click_col], errors="coerce").fillna(0).sum())
        amount = float(pd.to_numeric(rows.get("주문금액", 0), errors="coerce").fillna(0).sum())
        result.append({
            "label": f"{gender} {age}",
            "ctr": (clicks / sent) if sent else None,
            "spm": (amount / sent) if sent else None,
            "amount": amount,
        })
    return result


def _monthly_mms_share_stats(
    send_rows: pd.DataFrame,
    overall_df: pd.DataFrame | None,
    year: int,
    month: int,
) -> dict:
    """전체실적 주문금액 대비 MMS 주문금액 비중을 계산합니다."""
    result = {"amount": 0.0, "total_amount": 0.0, "share": None, "available": False}
    if send_rows is None or send_rows.empty:
        return result
    send_types = _monthly_send_type_series(send_rows)
    amounts = pd.to_numeric(send_rows.get("주문금액", 0), errors="coerce").fillna(0)
    result["amount"] = float(amounts.loc[send_types.eq("MMS")].sum())

    if overall_df is None or overall_df.empty or "_date" not in overall_df.columns:
        return result
    overall_dates = pd.to_datetime(overall_df["_date"], errors="coerce")
    mask = overall_dates.dt.year.eq(int(year)) & overall_dates.dt.month.eq(int(month))
    total = float(pd.to_numeric(overall_df.loc[mask, "주문금액"], errors="coerce").fillna(0).sum())
    result["total_amount"] = total
    if total > 0:
        result["share"] = result["amount"] / total
        result["available"] = True
    return result



def _monthly_mms_share_stats_range(
    send_rows: pd.DataFrame,
    overall_df: pd.DataFrame | None,
    start_date,
    end_date,
    channel: str = "MMS",
) -> dict:
    """선택 기간의 전체실적 주문금액 대비 선택 채널(MMS/RCS) 주문금액 비중을 계산합니다."""
    result = {"amount": 0.0, "total_amount": 0.0, "share": None, "available": False}
    if send_rows is None or send_rows.empty:
        return result
    channel = "RCS" if str(channel).upper() == "RCS" else "MMS"
    send_types = _monthly_channel_hints(send_rows).replace("", "MMS")
    amounts = pd.to_numeric(send_rows.get("주문금액", 0), errors="coerce").fillna(0)
    result["amount"] = float(amounts.loc[send_types.eq(channel)].sum())

    if overall_df is None or overall_df.empty or "_date" not in overall_df.columns:
        return result
    start_ts = pd.Timestamp(start_date).normalize()
    end_ts = pd.Timestamp(end_date).normalize()
    overall_dates = pd.to_datetime(overall_df["_date"], errors="coerce").dt.normalize()
    mask = overall_dates.notna() & overall_dates.between(start_ts, end_ts, inclusive="both")
    total = float(pd.to_numeric(overall_df.loc[mask, "주문금액"], errors="coerce").fillna(0).sum())
    result["total_amount"] = total
    if total > 0:
        result["share"] = result["amount"] / total
        result["available"] = True
    return result

def _monthly_operation_performance(
    product_rows: pd.DataFrame, include_target_new: bool = False,
) -> pd.DataFrame:
    """월간실적에서 유사신규와 신규(타겟)을 합산해 상품 구성 성과를 생성합니다."""
    columns = [
        "구분", "전체", "전체 비중", "300만원 이상", "300만원 이상 비중",
        "100만원 미만", "100만원 미만 비중", "주문금액", "평균금액",
    ]
    if product_rows is None or product_rows.empty:
        return pd.DataFrame(columns=columns)
    labels = _weekly_normalize_operation_labels(product_rows)
    if labels is None:
        labels = pd.Series("미분류", index=product_rows.index)
    labels = labels.reindex(product_rows.index).fillna("").astype(str)
    normalized = pd.Series("미분류", index=product_rows.index, dtype="object")
    rerun_mask = labels.str.contains("재편성", na=False)
    # 실적 요인 분석 등 기존 호출에는 영향을 주지 않고 월간실적에서만 확장합니다.
    similar_mask = (
        _operation_similar_target_mask(labels)
        if include_target_new else labels.str.contains("유사신규", na=False)
    ) & ~rerun_mask
    similar_label = "유사신규 / 신규(타겟)" if include_target_new else "유사신규"
    normalized.loc[rerun_mask] = "재편성"
    normalized.loc[similar_mask] = similar_label
    normalized.loc[labels.str.contains("신규", na=False) & ~similar_mask & ~rerun_mask] = "신규"
    amounts = pd.to_numeric(product_rows.get("주문금액", 0), errors="coerce").fillna(0)
    total = int(len(product_rows))
    rows = []
    for name in ["재편성", similar_label, "신규"]:
        mask = normalized.eq(name)
        count = int(mask.sum())
        high = int((mask & amounts.ge(3_000_000)).sum())
        low = int((mask & amounts.lt(1_000_000)).sum())
        amount = float(amounts.loc[mask].sum())
        rows.append({
            "구분": name,
            "전체": count,
            "전체 비중": (count / total) if total else 0.0,
            "300만원 이상": high,
            "300만원 이상 비중": (high / count) if count else 0.0,
            "100만원 미만": low,
            "100만원 미만 비중": (low / count) if count else 0.0,
            "주문금액": amount,
            "평균금액": (amount / count) if count else 0.0,
        })
    return pd.DataFrame(rows, columns=columns)


def _monthly_top_products(product_rows: pd.DataFrame, top_n: int | None = 10) -> pd.DataFrame:
    """TOP 상품을 동일 알파코드+쇼라코드 기준으로 한 상품으로 합산합니다.

    같은 코드 조합의 상품명이 시점별로 조금 다르거나 신규/재편성 구분이 달라도
    TOP 상품 표에서는 한 행으로 합치고 주문금액과 실제 발송횟수를 누적합니다.
    코드가 모두 없는 행만 정리된 상품명을 대체 식별키로 사용합니다.
    """
    columns = ["구분", "알파코드", "쇼라코드", "상품명", "발송횟수", "주문금액", "평균금액"]
    if product_rows is None or product_rows.empty or "상품명" not in product_rows.columns:
        return pd.DataFrame(columns=columns)

    work = product_rows.copy()
    work["상품명"] = work["상품명"].map(_monthly_clean_product_name)
    labels = _weekly_normalize_operation_labels(work)
    work["구분"] = labels.reindex(work.index).fillna("") if labels is not None else ""
    work["구분"] = work["구분"].map(
        lambda value: "재편성" if "재편성" in str(value)
        else ("유사신규 / 신규(타겟)" if bool(_operation_similar_target_mask(pd.Series([value])).iloc[0])
              else ("신규" if "신규" in str(value) else "미분류"))
    )

    for col in ["알파코드", "쇼라코드"]:
        if col not in work.columns:
            work[col] = ""
        work[col] = work[col].map(clean_identifier_value)

    work["주문금액"] = pd.to_numeric(work.get("주문금액", 0), errors="coerce").fillna(0)
    work["_send_run_key"] = _monthly_send_run_key_series(work)
    work["_date_sort"] = pd.to_datetime(work.get("_date"), errors="coerce")

    # 같은 알파+쇼라 코드 조합은 무조건 하나의 상품으로 봅니다.
    # 코드가 둘 다 없을 때만 상품명을 대체키로 사용해 서로 다른 무코드 상품이 합쳐지는 것을 막습니다.
    code_present = work["알파코드"].ne("") | work["쇼라코드"].ne("")
    work["_product_group_key"] = (
        "CODE|" + work["알파코드"].astype(str) + "|" + work["쇼라코드"].astype(str)
    )
    work.loc[~code_present, "_product_group_key"] = (
        "NAME|" + work.loc[~code_present, "상품명"].fillna("").astype(str).str.strip()
    )

    rows = []
    for _, group in work.groupby("_product_group_key", sort=False, dropna=False):
        ordered = group.sort_values(["_date_sort"], kind="stable", na_position="first")
        latest = ordered.iloc[-1]

        # 최신 비어있지 않은 상품명/구분을 대표값으로 사용합니다.
        nonblank_names = ordered["상품명"].fillna("").astype(str).str.strip()
        nonblank_names = nonblank_names[nonblank_names.ne("")]
        product_name = nonblank_names.iloc[-1] if not nonblank_names.empty else ""

        nonblank_types = ordered["구분"].fillna("").astype(str).str.strip()
        nonblank_types = nonblank_types[nonblank_types.ne("")]
        operation_type = nonblank_types.iloc[-1] if not nonblank_types.empty else "미분류"

        send_count = int(group["_send_run_key"].nunique(dropna=True))
        amount = float(pd.to_numeric(group["주문금액"], errors="coerce").fillna(0).sum())
        rows.append({
            "구분": operation_type,
            "알파코드": clean_identifier_value(latest.get("알파코드", "")),
            "쇼라코드": clean_identifier_value(latest.get("쇼라코드", "")),
            "상품명": _monthly_clean_product_name(product_name),
            "발송횟수": send_count,
            "주문금액": amount,
            "평균금액": (amount / send_count) if send_count else 0.0,
        })

    grouped = pd.DataFrame(rows, columns=columns)
    if grouped.empty:
        return grouped
    grouped = grouped.sort_values(["주문금액", "발송횟수"], ascending=[False, False], kind="stable")
    if top_n is not None:
        grouped = grouped.head(int(top_n))
    return grouped[columns]


def _monthly_small_categories(product_rows: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    columns = ["소카테고리", "상품수", "상품 비중", "주문금액", "주문 비중", "평균금액"]
    category_col = first_col(product_rows, ["소카", "소카테고리", "소분류", "세부카테고리"])
    if product_rows is None or product_rows.empty or not category_col:
        return pd.DataFrame(columns=columns)
    work = product_rows.copy()
    work[category_col] = work[category_col].fillna("미분류").astype(str).str.strip().replace("", "미분류")
    work["주문금액"] = pd.to_numeric(work.get("주문금액", 0), errors="coerce").fillna(0)
    grouped = work.groupby(category_col, as_index=False, dropna=False).agg(
        상품수=("상품명", "size"), 주문금액=("주문금액", "sum")
    )
    total_count = float(grouped["상품수"].sum())
    total_amount = float(grouped["주문금액"].sum())
    grouped["상품 비중"] = grouped["상품수"] / total_count if total_count else 0.0
    grouped["주문 비중"] = grouped["주문금액"] / total_amount if total_amount else 0.0
    grouped["평균금액"] = grouped["주문금액"].div(grouped["상품수"].replace(0, pd.NA)).fillna(0)
    grouped = grouped.rename(columns={category_col: "소카테고리"})
    return grouped.sort_values("주문금액", ascending=False).head(top_n)[columns]


def _monthly_weekly_trend(send_rows: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "주차", "기간", "주문금액", "SPM", "CTR", "CVR",
        "발송횟수", "MMS발송횟수", "RCS발송횟수", "상품수",
        "MMS발송건수", "MMS클릭수", "MMS평균CTR",
        "RCS발송건수", "RCS클릭수", "RCS평균CTR",
        "MMS주문건수", "MMSCVR", "RCS주문건수", "RCSCVR",
        "전체발송건수", "전체클릭수", "전체주문건수",
    ]
    if send_rows is None or send_rows.empty or "_date" not in send_rows.columns:
        return pd.DataFrame(columns=columns)

    work = send_rows.copy()
    work["_monthly_date"] = pd.to_datetime(work["_date"], errors="coerce").dt.normalize()
    work = work[work["_monthly_date"].notna()].copy()
    if work.empty:
        return pd.DataFrame(columns=columns)

    work["_week_start"] = _monthly_week_start_series(work)
    send_col = first_col(work, ["발송 성공 건수", "총 발송 건수"])
    click_col = first_col(work, ["클릭 수(uniq)", "클릭 수"])
    work["_sent"] = pd.to_numeric(work[send_col], errors="coerce").fillna(0) if send_col else 0.0
    work["_click"] = pd.to_numeric(work[click_col], errors="coerce").fillna(0) if click_col else 0.0
    work["_orders"] = pd.to_numeric(work.get("주문건수", 0), errors="coerce").fillna(0)
    work["_amount"] = pd.to_numeric(work.get("주문금액", 0), errors="coerce").fillna(0)

    # 주문금액/SPM/CVR은 기존 월간 집계 기준을 그대로 유지합니다.
    grouped = work.groupby("_week_start", as_index=False).agg(
        _sent=("_sent", "sum"), _click=("_click", "sum"),
        _orders=("_orders", "sum"), 주문금액=("_amount", "sum"),
        _min_date=("_monthly_date", "min"), _max_date=("_monthly_date", "max"),
    ).sort_values("_week_start")
    grouped["주차"] = grouped["_week_start"].dt.strftime("%m%d") + "주차"
    grouped["기간"] = grouped.apply(
        lambda r: f"{r['_min_date'].month}/{r['_min_date'].day}~{r['_max_date'].month}/{r['_max_date'].day}",
        axis=1,
    )

    # CTR/SPM 및 hover 상세값은 모두 같은 실제 발송 집계 테이블을 사용합니다.
    # CTR은 'CTR 값의 평균'이 아니라 반드시 클릭수(Uniq) 합계 ÷ 발송건수 합계입니다.
    graph_rows = _monthly_graph_aggregate(work)
    detail_rows = []
    if graph_rows is not None and not graph_rows.empty:
        graph_rows = graph_rows.copy()
        graph_rows["_week_start"] = _monthly_week_start_series(graph_rows)
        if "_graph_channel" not in graph_rows.columns:
            graph_rows["_graph_channel"] = _monthly_send_type_series(graph_rows)
        else:
            graph_rows["_graph_channel"] = graph_rows["_graph_channel"].fillna("MMS").astype(str)
        graph_rows["_graph_send"] = pd.to_numeric(
            graph_rows.get("_graph_send", 0), errors="coerce"
        ).fillna(0)
        graph_rows["_graph_click_uniq"] = pd.to_numeric(
            graph_rows.get("_graph_click_uniq", 0), errors="coerce"
        ).fillna(0)
        graph_rows["상품수"] = pd.to_numeric(
            graph_rows.get("상품수", 0), errors="coerce"
        ).fillna(0)
        graph_rows["주문건수"] = pd.to_numeric(
            graph_rows.get("주문건수", 0), errors="coerce"
        ).fillna(0)

        for week_start, week_rows in graph_rows.groupby("_week_start", sort=False):
            mms_rows = week_rows[week_rows["_graph_channel"].eq("MMS")]
            rcs_rows = week_rows[week_rows["_graph_channel"].eq("RCS")]

            def _channel_totals(rows: pd.DataFrame):
                sent = float(rows["_graph_send"].sum()) if not rows.empty else 0.0
                clicks = float(rows["_graph_click_uniq"].sum()) if not rows.empty else 0.0
                orders = float(rows["주문건수"].sum()) if not rows.empty else 0.0
                ctr = (clicks / sent) if sent > 0 else None
                cvr = (orders / clicks) if clicks > 0 else None
                return sent, clicks, orders, ctr, cvr

            mms_sent, mms_clicks, mms_orders, mms_ctr, mms_cvr = _channel_totals(mms_rows)
            rcs_sent, rcs_clicks, rcs_orders, rcs_ctr, rcs_cvr = _channel_totals(rcs_rows)
            total_sent = mms_sent + rcs_sent
            total_clicks = mms_clicks + rcs_clicks
            total_orders = mms_orders + rcs_orders

            detail_rows.append({
                "_week_start": week_start,
                "발송횟수": int(len(week_rows)),
                "MMS발송횟수": int(len(mms_rows)),
                "RCS발송횟수": int(len(rcs_rows)),
                "상품수": int(round(float(week_rows["상품수"].sum()))),
                "MMS발송건수": mms_sent,
                "MMS클릭수": mms_clicks,
                "MMS평균CTR": mms_ctr,
                "RCS발송건수": rcs_sent,
                "RCS클릭수": rcs_clicks,
                "RCS평균CTR": rcs_ctr,
                "MMS주문건수": mms_orders,
                "MMSCVR": mms_cvr,
                "RCS주문건수": rcs_orders,
                "RCSCVR": rcs_cvr,
                "전체발송건수": total_sent,
                "전체클릭수": total_clicks,
                "전체주문건수": total_orders,
            })

    details = pd.DataFrame(detail_rows)
    if not details.empty:
        grouped = grouped.merge(details, on="_week_start", how="left")

    for count_col in ["발송횟수", "MMS발송횟수", "RCS발송횟수", "상품수"]:
        if count_col not in grouped.columns:
            grouped[count_col] = 0
        grouped[count_col] = pd.to_numeric(grouped[count_col], errors="coerce").fillna(0).astype(int)

    for value_col in [
        "MMS발송건수", "MMS클릭수", "RCS발송건수", "RCS클릭수",
        "MMS주문건수", "RCS주문건수", "전체발송건수", "전체클릭수", "전체주문건수"
    ]:
        if value_col not in grouped.columns:
            grouped[value_col] = 0.0
        grouped[value_col] = pd.to_numeric(grouped[value_col], errors="coerce").fillna(0.0)

    for rate_col in ["MMS평균CTR", "RCS평균CTR", "MMSCVR", "RCSCVR"]:
        if rate_col not in grouped.columns:
            grouped[rate_col] = pd.NA

    # 메인 CTR도 hover와 동일하게 전체 클릭수(Uniq) ÷ 전체 발송건수로 계산합니다.
    grouped["CTR"] = grouped["전체클릭수"].div(
        grouped["전체발송건수"].replace(0, pd.NA)
    ).fillna(0)
    grouped["SPM"] = grouped["주문금액"].div(
        grouped["_sent"].replace(0, pd.NA)
    ).fillna(0)
    grouped["CVR"] = grouped["_orders"].div(
        grouped["_click"].replace(0, pd.NA)
    ).fillna(0)

    return grouped[columns]


def _monthly_trend_charts(trend: pd.DataFrame) -> tuple[go.Figure, go.Figure]:
    labels = trend["주차"].tolist() if not trend.empty else []

    amount_hover = []
    ctr_hover = []
    cvr_hover = []
    if not trend.empty:
        for _, row in trend.iterrows():
            week_text = _html.escape(str(row.get("주차", "")))
            period_text = _html.escape(str(row.get("기간", "")))

            amount_hover.append(
                f'<b>{week_text} · {period_text}</b>'
                f'<br>────────────────────────'
                f'<br><b>항목&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;값</b>'
                f'<br>발송 횟수&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{int(row.get("발송횟수", 0) or 0):,}회'
                f'<br>MMS 발송&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{int(row.get("MMS발송횟수", 0) or 0):,}회'
                f'<br>RCS 발송&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{int(row.get("RCS발송횟수", 0) or 0):,}회'
                f'<br>상품수&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{int(row.get("상품수", 0) or 0):,}개'
            )

            mms_ctr = row.get("MMS평균CTR")
            rcs_ctr = row.get("RCS평균CTR")
            mms_ctr_text = f'{float(mms_ctr)*100:.1f}%' if pd.notna(mms_ctr) else '-'
            rcs_ctr_text = f'{float(rcs_ctr)*100:.1f}%' if pd.notna(rcs_ctr) else '-'
            total_ctr = float(row.get("CTR", 0) or 0)

            ctr_hover.append(
                f'<b>{week_text} · {period_text}</b>'
                f'<br>────────────────────────────────────'
                f'<br><b>구분&nbsp;&nbsp;발송횟수&nbsp;&nbsp;&nbsp;발송건수&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;클릭수&nbsp;&nbsp;&nbsp;&nbsp;CTR</b>'
                f'<br>MMS&nbsp;&nbsp;&nbsp;{int(row.get("MMS발송횟수", 0) or 0):>3,}회&nbsp;&nbsp;&nbsp;'
                f'{int(round(float(row.get("MMS발송건수", 0) or 0))):>9,}&nbsp;&nbsp;&nbsp;'
                f'{int(round(float(row.get("MMS클릭수", 0) or 0))):>7,}&nbsp;&nbsp;&nbsp;{mms_ctr_text}'
                f'<br>RCS&nbsp;&nbsp;&nbsp;{int(row.get("RCS발송횟수", 0) or 0):>3,}회&nbsp;&nbsp;&nbsp;'
                f'{int(round(float(row.get("RCS발송건수", 0) or 0))):>9,}&nbsp;&nbsp;&nbsp;'
                f'{int(round(float(row.get("RCS클릭수", 0) or 0))):>7,}&nbsp;&nbsp;&nbsp;{rcs_ctr_text}'
                f'<br>────────────────────────────────────'
                f'<br><b>전체&nbsp;&nbsp;&nbsp;{int(row.get("발송횟수", 0) or 0):>3,}회&nbsp;&nbsp;&nbsp;'
                f'{int(round(float(row.get("전체발송건수", 0) or 0))):>9,}&nbsp;&nbsp;&nbsp;'
                f'{int(round(float(row.get("전체클릭수", 0) or 0))):>7,}&nbsp;&nbsp;&nbsp;{total_ctr*100:.1f}%</b>'
            )

            mms_cvr = row.get("MMSCVR")
            rcs_cvr = row.get("RCSCVR")
            mms_cvr_text = f'{float(mms_cvr)*100:.1f}%' if pd.notna(mms_cvr) else '-'
            rcs_cvr_text = f'{float(rcs_cvr)*100:.1f}%' if pd.notna(rcs_cvr) else '-'
            total_cvr = float(row.get("CVR", 0) or 0)
            cvr_hover.append(
                f'<b>{week_text} · {period_text}</b>'
                f'<br>────────────────────────────────────'
                f'<br><b>구분&nbsp;&nbsp;발송횟수&nbsp;&nbsp;&nbsp;&nbsp;클릭수&nbsp;&nbsp;&nbsp;주문건수&nbsp;&nbsp;&nbsp;CVR</b>'
                f'<br>MMS&nbsp;&nbsp;&nbsp;{int(row.get("MMS발송횟수", 0) or 0):>3,}회&nbsp;&nbsp;&nbsp;'
                f'{int(round(float(row.get("MMS클릭수", 0) or 0))):>7,}&nbsp;&nbsp;&nbsp;'
                f'{int(round(float(row.get("MMS주문건수", 0) or 0))):>7,}&nbsp;&nbsp;&nbsp;{mms_cvr_text}'
                f'<br>RCS&nbsp;&nbsp;&nbsp;{int(row.get("RCS발송횟수", 0) or 0):>3,}회&nbsp;&nbsp;&nbsp;'
                f'{int(round(float(row.get("RCS클릭수", 0) or 0))):>7,}&nbsp;&nbsp;&nbsp;'
                f'{int(round(float(row.get("RCS주문건수", 0) or 0))):>7,}&nbsp;&nbsp;&nbsp;{rcs_cvr_text}'
                f'<br>────────────────────────────────────'
                f'<br><b>전체&nbsp;&nbsp;&nbsp;{int(row.get("발송횟수", 0) or 0):>3,}회&nbsp;&nbsp;&nbsp;'
                f'{int(round(float(row.get("전체클릭수", 0) or 0))):>7,}&nbsp;&nbsp;&nbsp;'
                f'{int(round(float(row.get("전체주문건수", 0) or 0))):>7,}&nbsp;&nbsp;&nbsp;{total_cvr*100:.1f}%</b>'
            )

    dark_hover = _monthly_hoverlabel_style()

    amount_fig = make_subplots(specs=[[{"secondary_y": True}]])
    amount_fig.add_trace(go.Bar(
        x=labels, y=trend.get("주문금액", pd.Series(dtype=float)) / 1_000_000,
        name="주문금액(백만원)", marker_color="#2f80ed",
        text=[f"{v/1_000_000:.1f}" for v in trend.get("주문금액", [])], textposition="outside",
        cliponaxis=False,
        customdata=amount_hover,
        hovertemplate="%{customdata}<br>────────────────────────<br><b>주문금액&nbsp;&nbsp;&nbsp;%{y:.1f}백만원</b><extra></extra>",
    ), secondary_y=False)
    amount_fig.add_trace(go.Scatter(
        x=labels, y=trend.get("SPM", pd.Series(dtype=float)), name="SPM",
        mode="lines+markers+text", line=dict(color="#27ae60", width=3),
        text=[f"{v:.1f}" for v in trend.get("SPM", [])], textposition="top center",
        customdata=amount_hover,
        hovertemplate="%{customdata}<br>────────────────────────<br><b>SPM&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;%{y:.1f}</b><extra></extra>",
    ), secondary_y=True)
    amount_fig.update_yaxes(title_text="주문금액(백만원)", rangemode="tozero", secondary_y=False)
    amount_fig.update_yaxes(title_text="SPM", rangemode="tozero", showgrid=False, secondary_y=True)
    amount_fig.update_layout(
        title=dict(text="주차별 주문금액 · SPM", x=.5, xanchor="center"), height=410,
        margin=dict(l=55, r=60, t=60, b=80), plot_bgcolor="#fff",
        legend=dict(orientation="h", y=-.22, x=.5, xanchor="center"),
        hoverlabel=dark_hover,
    )

    rate_fig = go.Figure()
    rate_fig.add_trace(go.Scatter(
        x=labels, y=trend.get("CTR", pd.Series(dtype=float)) * 100, name="CTR",
        mode="lines+markers+text", line=dict(color="#2f80ed", width=3),
        text=[f"{v*100:.1f}%" for v in trend.get("CTR", [])], textposition="top center",
        customdata=ctr_hover,
        hovertemplate="%{customdata}<extra></extra>",
    ))
    rate_fig.add_trace(go.Scatter(
        x=labels, y=trend.get("CVR", pd.Series(dtype=float)) * 100, name="CVR",
        mode="lines+markers+text", line=dict(color="#8b5cf6", width=3),
        text=[f"{v*100:.1f}%" for v in trend.get("CVR", [])], textposition="bottom center",
        customdata=cvr_hover,
        hovertemplate="%{customdata}<extra></extra>",
    ))
    rate_fig.update_layout(
        title=dict(text="주차별 CTR · CVR", x=.5, xanchor="center"), height=410,
        margin=dict(l=55, r=35, t=60, b=80), plot_bgcolor="#fff",
        yaxis=dict(ticksuffix="%", tickformat=".1f", rangemode="tozero", gridcolor="#e5e7eb"),
        legend=dict(orientation="h", y=-.22, x=.5, xanchor="center"),
        hoverlabel=dark_hover,
    )
    return amount_fig, rate_fig



def _monthly_daily_trend(
    send_rows: pd.DataFrame,
    product_rows: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """선택 월의 실제 발송일 기준 일자별 주문금액·SPM·CTR·CVR과 상품·시간대 상세를 생성합니다."""
    columns = ["일자", "주문금액", "SPM", "CTR", "CVR", "상품상세", "시간대상세", "시간대CVR상세"]
    if send_rows is None or send_rows.empty or "_date" not in send_rows.columns:
        return pd.DataFrame(columns=columns)
    work = send_rows.copy()
    work["_monthly_date"] = pd.to_datetime(work["_date"], errors="coerce").dt.normalize()
    work = work[work["_monthly_date"].notna()].copy()
    if work.empty:
        return pd.DataFrame(columns=columns)
    send_col = first_col(work, ["발송 성공 건수", "총 발송 건수"])
    click_col = first_col(work, ["클릭 수(uniq)", "클릭 수"])
    work["_sent"] = pd.to_numeric(work[send_col], errors="coerce").fillna(0) if send_col else 0.0
    work["_click"] = pd.to_numeric(work[click_col], errors="coerce").fillna(0) if click_col else 0.0
    work["_orders"] = pd.to_numeric(work.get("주문건수", 0), errors="coerce").fillna(0)
    work["_amount"] = pd.to_numeric(work.get("주문금액", 0), errors="coerce").fillna(0)
    grouped = work.groupby("_monthly_date", as_index=False).agg(
        _sent=("_sent", "sum"), _click=("_click", "sum"),
        _orders=("_orders", "sum"), 주문금액=("_amount", "sum"),
    ).sort_values("_monthly_date")
    grouped["일자"] = grouped["_monthly_date"].dt.strftime("%m/%d")
    grouped["SPM"] = grouped["주문금액"].div(grouped["_sent"].replace(0, pd.NA)).fillna(0)
    grouped["CTR"] = grouped["_click"].div(grouped["_sent"].replace(0, pd.NA)).fillna(0)
    grouped["CVR"] = grouped["_orders"].div(grouped["_click"].replace(0, pd.NA)).fillna(0)

    product_details = {}
    if (
        product_rows is not None
        and not product_rows.empty
        and "_date" in product_rows.columns
        and "상품명" in product_rows.columns
    ):
        detail_rows = product_rows.copy()
        detail_rows["_monthly_date"] = pd.to_datetime(
            detail_rows["_date"], errors="coerce"
        ).dt.normalize()
        detail_rows = detail_rows[detail_rows["_monthly_date"].notna()].copy()
        detail_rows["_product_name"] = (
            detail_rows["상품명"].fillna("상품명 없음").astype(str).str.strip()
            .replace("", "상품명 없음")
        )
        detail_rows["_product_amount"] = pd.to_numeric(
            detail_rows.get("주문금액", 0), errors="coerce"
        ).fillna(0)
        detail_rows = (
            detail_rows.groupby(["_monthly_date", "_product_name"], as_index=False)["_product_amount"]
            .sum()
            .sort_values(["_monthly_date", "_product_amount"], ascending=[True, False], kind="stable")
        )
        for detail_date, detail_group in detail_rows.groupby("_monthly_date", sort=False):
            product_details[detail_date] = "<br>".join(
                f'{_html.escape(str(row["_product_name"]))} {float(row["_product_amount"]):,.0f}원'
                for _, row in detail_group.iterrows()
            )

    grouped["상품상세"] = grouped["_monthly_date"].map(product_details).fillna("상품별 데이터 없음")

    # CTR hover에 실제 시간대·발송유형별 발송건수/클릭수/CTR을 표시합니다.
    time_details = {}
    graph_rows = _monthly_graph_aggregate(work)
    if graph_rows is not None and not graph_rows.empty:
        graph_rows = graph_rows.copy()
        graph_rows["_monthly_date"] = pd.to_datetime(
            graph_rows.get("_date"), errors="coerce"
        ).dt.normalize()
        if "_graph_channel" not in graph_rows.columns:
            graph_rows["_graph_channel"] = _monthly_send_type_series(graph_rows)
        else:
            graph_rows["_graph_channel"] = graph_rows["_graph_channel"].fillna("MMS").astype(str)
        graph_rows["_graph_time"] = (
            graph_rows["_graph_time"].map(_v4482_time_key)
            if "_graph_time" in graph_rows.columns
            else (graph_rows["시간대"].map(_v4482_time_key) if "시간대" in graph_rows.columns else "")
        )
        graph_rows["_graph_send"] = pd.to_numeric(
            graph_rows.get("_graph_send", 0), errors="coerce"
        ).fillna(0)
        graph_rows["_graph_click_uniq"] = pd.to_numeric(
            graph_rows.get("_graph_click_uniq", 0), errors="coerce"
        ).fillna(0)
        graph_rows["주문건수"] = pd.to_numeric(
            graph_rows.get("주문건수", 0), errors="coerce"
        ).fillna(0)
        graph_rows = graph_rows[graph_rows["_monthly_date"].notna()].copy()
        graph_rows = graph_rows.sort_values(
            ["_monthly_date", "_graph_time", "_graph_channel"], kind="stable"
        )
        cvr_time_details = {}
        for detail_date, detail_group in graph_rows.groupby("_monthly_date", sort=False):
            ctr_lines = [
                "<b>시간대별 CTR 상세</b>",
                "────────────────────────────────────",
                "<b>시간&nbsp;&nbsp;&nbsp;&nbsp;유형&nbsp;&nbsp;&nbsp;발송건수&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;클릭수&nbsp;&nbsp;&nbsp;&nbsp;CTR</b>",
            ]
            cvr_lines = [
                "<b>시간대별 CVR 상세</b>",
                "────────────────────────────────────",
                "<b>시간&nbsp;&nbsp;&nbsp;&nbsp;유형&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;클릭수&nbsp;&nbsp;&nbsp;주문건수&nbsp;&nbsp;&nbsp;CVR</b>",
            ]
            for _, detail_row in detail_group.iterrows():
                sent = float(detail_row.get("_graph_send", 0) or 0)
                clicks = float(detail_row.get("_graph_click_uniq", 0) or 0)
                orders = float(detail_row.get("주문건수", 0) or 0)
                ctr = (clicks / sent) if sent > 0 else 0.0
                cvr = (orders / clicks) if clicks > 0 else 0.0
                time_text = str(detail_row.get("_graph_time", "") or "-")
                channel_text = str(detail_row.get("_graph_channel", "") or "-")
                ctr_lines.append(
                    f'{_html.escape(time_text):<7}&nbsp;{_html.escape(channel_text):<4}&nbsp;&nbsp;'
                    f'{int(round(sent)):>9,}&nbsp;&nbsp;&nbsp;{int(round(clicks)):>7,}&nbsp;&nbsp;&nbsp;{ctr*100:.1f}%'
                )
                cvr_lines.append(
                    f'{_html.escape(time_text):<7}&nbsp;{_html.escape(channel_text):<4}&nbsp;&nbsp;'
                    f'{int(round(clicks)):>7,}&nbsp;&nbsp;&nbsp;{int(round(orders)):>7,}&nbsp;&nbsp;&nbsp;{cvr*100:.1f}%'
                )
            time_details[detail_date] = "<br>".join(ctr_lines)
            cvr_time_details[detail_date] = "<br>".join(cvr_lines)
    else:
        cvr_time_details = {}
    grouped["시간대상세"] = grouped["_monthly_date"].map(time_details).fillna("시간대별 데이터 없음")
    grouped["시간대CVR상세"] = grouped["_monthly_date"].map(cvr_time_details).fillna("시간대별 데이터 없음")
    return grouped[columns]


def _monthly_daily_trend_charts(trend: pd.DataFrame) -> tuple[go.Figure, go.Figure]:
    labels = trend["일자"].tolist() if not trend.empty else []
    product_details = trend.get(
        "상품상세", pd.Series("상품별 데이터 없음", index=trend.index)
    ).tolist()
    amount_custom = [
        f"<b>{_html.escape(str(day))}</b><br>────────────────────────<br>"
        f"<b>상품별 주문금액</b><br>{details}"
        for day, details in zip(labels, product_details)
    ]

    amount_fig = make_subplots(specs=[[{"secondary_y": True}]])
    amount_fig.add_trace(go.Bar(
        x=labels, y=trend.get("주문금액", pd.Series(dtype=float)) / 1_000_000,
        name="주문금액(백만원)", marker_color="#2f80ed",
        text=[f"{v/1_000_000:.1f}" for v in trend.get("주문금액", [])], textposition="outside",
        cliponaxis=False, customdata=amount_custom,
        hovertemplate="%{customdata}<br>────────────────────────<br><b>주문금액&nbsp;&nbsp;&nbsp;%{y:.1f}백만원</b><extra></extra>",
    ), secondary_y=False)
    amount_fig.add_trace(go.Scatter(
        x=labels, y=trend.get("SPM", pd.Series(dtype=float)), name="SPM",
        mode="lines+markers+text", line=dict(color="#27ae60", width=3),
        text=[f"{v:.1f}" for v in trend.get("SPM", [])], textposition="top center",
        hovertemplate="<b>%{x}</b><br>────────────────────────<br><b>항목&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;값</b><br>SPM&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;%{y:.1f}<extra></extra>",
    ), secondary_y=True)
    amount_fig.update_yaxes(title_text="주문금액(백만원)", rangemode="tozero", secondary_y=False)
    amount_fig.update_yaxes(title_text="SPM", rangemode="tozero", showgrid=False, secondary_y=True)
    amount_fig.update_layout(
        title=dict(text="일자별 주문금액 · SPM", x=.5, xanchor="center"), height=410,
        margin=dict(l=55, r=60, t=60, b=90), plot_bgcolor="#fff",
        xaxis=dict(tickangle=-45),
        legend=dict(orientation="h", y=-.27, x=.5, xanchor="center"),
        hoverlabel=_monthly_hoverlabel_style(), hovermode="closest",
    )

    rate_fig = go.Figure()
    rate_fig.add_trace(go.Scatter(
        x=labels, y=trend.get("CTR", pd.Series(dtype=float)) * 100, name="CTR",
        mode="lines+markers+text", line=dict(color="#2f80ed", width=3),
        text=[f"{v*100:.1f}%" for v in trend.get("CTR", [])], textposition="top center",
        customdata=trend.get(
            "시간대상세", pd.Series("시간대별 데이터 없음", index=trend.index)
        ).tolist(),
        hovertemplate="<b>%{x}</b><br>────────────────────────────────────<br><b>전체 CTR&nbsp;&nbsp;%{y:.1f}%</b><br><br>%{customdata}<extra></extra>",
    ))
    rate_fig.add_trace(go.Scatter(
        x=labels, y=trend.get("CVR", pd.Series(dtype=float)) * 100, name="CVR",
        mode="lines+markers+text", line=dict(color="#8b5cf6", width=3),
        text=[f"{v*100:.1f}%" for v in trend.get("CVR", [])], textposition="bottom center",
        customdata=trend.get(
            "시간대CVR상세", pd.Series("시간대별 데이터 없음", index=trend.index)
        ).tolist(),
        hovertemplate="<b>%{x}</b><br>────────────────────────────────────<br><b>전체 CVR&nbsp;&nbsp;%{y:.1f}%</b><br><br>%{customdata}<extra></extra>",
    ))
    rate_fig.update_layout(
        title=dict(text="일자별 CTR · CVR", x=.5, xanchor="center"), height=410,
        margin=dict(l=55, r=35, t=60, b=90), plot_bgcolor="#fff",
        xaxis=dict(tickangle=-45),
        yaxis=dict(ticksuffix="%", tickformat=".1f", rangemode="tozero", gridcolor="#e5e7eb"),
        legend=dict(orientation="h", y=-.27, x=.5, xanchor="center"),
        hoverlabel=_monthly_hoverlabel_style(), hovermode="closest",
    )
    return amount_fig, rate_fig

def _build_monthly_performance_bundle(
    products_df: pd.DataFrame,
    sends_df: pd.DataFrame,
    overall_df: pd.DataFrame,
    year: int,
    month: int,
) -> dict:
    product_rows = _monthly_clean_product_names(_monthly_period_rows(products_df, year, month))
    send_rows = _monthly_period_rows(sends_df, year, month)
    prev_year, prev_month = _monthly_previous_period(year, month)
    prev_products = _monthly_clean_product_names(_monthly_period_rows(products_df, prev_year, prev_month))
    prev_sends = _monthly_period_rows(sends_df, prev_year, prev_month)
    trend = _monthly_weekly_trend(send_rows)
    amount_chart, rate_chart = _monthly_trend_charts(trend)
    daily_trend = _monthly_daily_trend(send_rows, product_rows)
    daily_amount_chart, daily_rate_chart = _monthly_daily_trend_charts(daily_trend)
    return {
        "products": product_rows,
        "sends": send_rows,
        "previous_products": prev_products,
        "previous_sends": prev_sends,
        "metrics": _monthly_summary_metrics(product_rows, send_rows),
        "previous_metrics": _monthly_summary_metrics(prev_products, prev_sends),
        "targets": _monthly_target_metrics(send_rows),
        "previous_targets": _monthly_target_metrics(prev_sends),
        "mms": _monthly_mms_share_stats(send_rows, overall_df, year, month),
        "previous_mms": _monthly_mms_share_stats(prev_sends, overall_df, prev_year, prev_month),
        "operation": _monthly_operation_performance(product_rows, include_target_new=True),
        "categories": _monthly_small_categories(product_rows),
        "top_products": _monthly_top_products(product_rows),
        "trend": trend,
        "amount_chart": amount_chart,
        "rate_chart": rate_chart,
        "daily_trend": daily_trend,
        "daily_amount_chart": daily_amount_chart,
        "daily_rate_chart": daily_rate_chart,
        "previous_year": prev_year,
        "previous_month": prev_month,
    }


def _build_monthly_performance_bundle_range(
    products_df: pd.DataFrame,
    sends_df: pd.DataFrame,
    overall_df: pd.DataFrame,
    start_date,
    end_date,
) -> dict:
    """월간실적에서 선택한 일자 구간과 전월 동일 일자 구간을 비교합니다."""
    start_ts = pd.Timestamp(start_date).normalize()
    end_ts = pd.Timestamp(end_date).normalize()
    prev_start, prev_end = _monthly_previous_aligned_range(start_ts, end_ts)

    product_rows = _monthly_clean_product_names(_date_range_rows(products_df, start_ts, end_ts))
    send_rows = _date_range_rows(sends_df, start_ts, end_ts)
    prev_products = _monthly_clean_product_names(_date_range_rows(products_df, prev_start, prev_end))
    prev_sends = _date_range_rows(sends_df, prev_start, prev_end)

    trend = _monthly_weekly_trend(send_rows)
    amount_chart, rate_chart = _monthly_trend_charts(trend)
    daily_trend = _monthly_daily_trend(send_rows, product_rows)
    daily_amount_chart, daily_rate_chart = _monthly_daily_trend_charts(daily_trend)
    return {
        "products": product_rows,
        "sends": send_rows,
        "previous_products": prev_products,
        "previous_sends": prev_sends,
        "metrics": _monthly_summary_metrics(product_rows, send_rows),
        "previous_metrics": _monthly_summary_metrics(prev_products, prev_sends),
        "targets": _monthly_target_metrics(send_rows),
        "previous_targets": _monthly_target_metrics(prev_sends),
        "mms": _monthly_mms_share_stats_range(send_rows, overall_df, start_ts, end_ts),
        "previous_mms": _monthly_mms_share_stats_range(prev_sends, overall_df, prev_start, prev_end),
        "operation": _monthly_operation_performance(product_rows, include_target_new=True),
        "categories": _monthly_small_categories(product_rows),
        "top_products": _monthly_top_products(product_rows),
        "trend": trend,
        "amount_chart": amount_chart,
        "rate_chart": rate_chart,
        "daily_trend": daily_trend,
        "daily_amount_chart": daily_amount_chart,
        "daily_rate_chart": daily_rate_chart,
        "period_start": start_ts,
        "period_end": end_ts,
        "previous_start": prev_start,
        "previous_end": prev_end,
    }


_COUPON_SOURCE_COLUMNS = {
    "5천원 적용": ["상품쿠폰적용(5000)", "상품쿠폰적용(5,000)", "상품쿠폰적용5000"],
    "3천원 적용": ["상품쿠폰적용(3000)", "상품쿠폰적용(3,000)", "상품쿠폰적용3000"],
    "그 외 적용": ["상품쿠폰적용(나머지)", "상품 쿠폰 적용(나머지)", "상품쿠폰적용나머지"],
}


def _coupon_find_column(df: pd.DataFrame, candidates: list[str]) -> str | None:
    """공백 차이가 있는 쿠폰 컬럼도 같은 컬럼으로 인식합니다."""
    normalized = {
        re.sub(r"\s+", "", str(column)): column
        for column in df.columns
    }
    for candidate in candidates:
        if candidate in df.columns:
            return candidate
        matched = normalized.get(re.sub(r"\s+", "", candidate))
        if matched is not None:
            return matched
    return None


def _prepare_coupon_rows(product_rows: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """상품 로우를 쿠폰 현황 집계용 공통 컬럼으로 정리합니다."""
    if product_rows is None or product_rows.empty:
        return pd.DataFrame(), []

    work = product_rows.copy()
    inferred_channel = _weekly_send_type_series(work).reindex(work.index).fillna("MMS")
    coupon_type_col = first_col(work, ["유형", "발송유형", "발송 유형", "발송방식", "발송 방식"])
    if coupon_type_col:
        explicit_channel = work[coupon_type_col].fillna("").astype(str).map(
            lambda value: (
                "RCS" if ("RCS" in value.upper() or "CAROUSEL" in value.upper() or "캐러셀" in value)
                else ("MMS" if ("MMS" in value.upper() or "멀티미디어" in value) else "")
            )
        )
        work["발송 유형"] = explicit_channel.where(explicit_channel.ne(""), inferred_channel)
    else:
        work["발송 유형"] = inferred_channel
    missing = []
    for target, candidates in _COUPON_SOURCE_COLUMNS.items():
        source = _coupon_find_column(work, candidates)
        if source is None:
            missing.append(candidates[0])
            work[target] = 0.0
        else:
            work[target] = pd.to_numeric(work[source], errors="coerce").fillna(0)

    for column in ["주문건수", "주문수량", "주문금액"]:
        values = work[column] if column in work.columns else pd.Series(0, index=work.index)
        work[column] = pd.to_numeric(values, errors="coerce").fillna(0)

    # 제공된 세 종류의 쿠폰 적용 실적만 합산합니다.
    # 원본에 미적용 건수가 없으므로 0으로 가정하거나 전체 쿠폰 사용률을 만들지 않습니다.
    work["쿠폰 적용 합계"] = work["5천원 적용"] + work["3천원 적용"] + work["그 외 적용"]
    for source, label in [
        ("5천원 적용", "5천원 비중"),
        ("3천원 적용", "3천원 비중"),
        ("그 외 적용", "그 외 비중"),
    ]:
        work[label] = safe_div(work[source], work["쿠폰 적용 합계"]).fillna(0)
    work["_coupon_product_key"] = _product_mix_product_keys(work)
    # 코드와 상품명이 모두 비어 있는 예외 행도 서로 다른 상품으로 세어
    # 월·주차·일자 상품수가 로우 수보다 과소 집계되지 않도록 합니다.
    blank_key = work["_coupon_product_key"].eq("")
    if blank_key.any():
        work.loc[blank_key, "_coupon_product_key"] = [
            f"ROW:{index}" for index in work.index[blank_key]
        ]
    return work, missing


def _coupon_group_summary(work: pd.DataFrame, group_columns: list[str]) -> pd.DataFrame:
    """월·주차·일자에 동일한 쿠폰 계산식을 적용합니다."""
    if work is None or work.empty:
        return pd.DataFrame()
    grouped = work.groupby(group_columns, as_index=False, dropna=False).agg(
        상품수=("_coupon_product_key", "nunique"),
        주문건수=("주문건수", "sum"),
        주문금액=("주문금액", "sum"),
        오천원적용=("5천원 적용", "sum"),
        삼천원적용=("3천원 적용", "sum"),
        기타적용=("그 외 적용", "sum"),
        적용합계=("쿠폰 적용 합계", "sum"),
    )
    for source, label in [
        ("오천원적용", "5천원 비중"),
        ("삼천원적용", "3천원 비중"),
        ("기타적용", "그 외 비중"),
    ]:
        grouped[label] = safe_div(grouped[source], grouped["적용합계"]).fillna(0)
    return grouped


def _coupon_format_summary(summary: pd.DataFrame, leading_columns: list[str]) -> pd.DataFrame:
    if summary is None or summary.empty:
        return pd.DataFrame()
    view = summary.copy()
    rename_map = {
        "오천원적용": "5천원 적용",
        "삼천원적용": "3천원 적용",
        "기타적용": "그 외 적용",
        "적용합계": "적용 합계",
    }
    view = view.rename(columns=rename_map)
    ordered = leading_columns + [
        "상품수", "주문건수", "주문금액", "5천원 적용", "3천원 적용",
        "그 외 적용", "적용 합계", "5천원 비중", "3천원 비중", "그 외 비중",
    ]
    view = view[[column for column in ordered if column in view.columns]].copy()
    for column in [
        "상품수", "주문건수", "주문금액", "5천원 적용",
        "3천원 적용", "그 외 적용", "적용 합계",
    ]:
        if column in view.columns:
            view[column] = pd.to_numeric(view[column], errors="coerce").fillna(0).round().astype(int)
    for column in ["5천원 비중", "3천원 비중", "그 외 비중"]:
        if column in view.columns:
            view[column] = pd.to_numeric(view[column], errors="coerce").fillna(0) * 100
    return clean_identifier_columns(view)


def _coupon_selected_rows(event, row_count: int) -> list[int]:
    selection = getattr(event, "selection", None)
    if selection is None and isinstance(event, dict):
        selection = event.get("selection", {})
    rows = getattr(selection, "rows", None)
    if rows is None and isinstance(selection, dict):
        rows = selection.get("rows", [])
    rows = list(rows or [])
    selected = []
    for row in rows:
        try:
            position = int(row)
        except (TypeError, ValueError):
            continue
        if 0 <= position < int(row_count) and position not in selected:
            selected.append(position)
    return selected


def _coupon_table_style(view: pd.DataFrame):
    """숫자 쉼표와 쿠폰 비중 셀 배경색을 함께 적용합니다."""
    if view is None or view.empty:
        return view

    def _share_background(value, color: str) -> str:
        try:
            percentage = max(0.0, min(100.0, float(value)))
        except (TypeError, ValueError):
            percentage = 0.0
        alpha = 0.10 + (percentage / 100.0) * 0.34
        return f"background-color: rgba({color}, {alpha:.3f}); color: #111827; font-weight: 750;"

    formatters = {}
    for column in [
        "전시순서", "상품수", "주문건수", "주문수량", "주문금액",
        "5천원 적용", "3천원 적용", "그 외 적용", "적용 합계",
    ]:
        if column in view.columns:
            formatters[column] = "{:,.0f}"
    for column in ["5천원 비중", "3천원 비중", "그 외 비중"]:
        if column in view.columns:
            formatters[column] = "{:.1f}%"

    styled = view.style.format(formatters, na_rep="-")
    for column, color in [
        ("5천원 비중", "191, 219, 254"),
        ("3천원 비중", "210, 217, 248"),
        ("그 외 비중", "225, 230, 237"),
    ]:
        if column in view.columns:
            styled = styled.map(
                lambda value, rgb=color: _share_background(value, rgb),
                subset=[column],
            )
    return styled



# Coupon dashboard (order-count / revenue split)
# 상품별 계산: 혜택가 × (5천원 + 3천원 + 기타 쿠폰 사용건수)
# 미사용 주문금액: 원본 주문금액 - 위 계산값
# 쿠폰 액면가 5,000원/3,000원은 주문금액 계산에서 차감하지 않습니다.


def _coupon_dashboard_prepare(product_rows: pd.DataFrame) -> tuple[pd.DataFrame, list[str], str | None]:
    """원본 상품별 주문금액을 쿠폰 사용건수에 따라 분리합니다.

    쿠폰 사용 주문금액 = 멤버십혜택가 * 쿠폰 적용 합계
    쿠폰 미사용 주문금액 = 원본 주문금액 - 쿠폰 사용 주문금액
    할인액은 차감하지 않습니다. 판매 수량/개별 주문 결제액에 따른
    실제 쿠폰 사용 주문 매출과는 다를 수 있는, 사용자 지정 계산값입니다.
    """
    work, missing = _prepare_coupon_rows(product_rows)
    if work.empty:
        return work, missing, None

    used = work["쿠폰 적용 합계"].astype(float)
    orders = work["주문건수"].astype(float)
    count_valid = (orders >= 0) & (used >= 0) & (used <= orders + 1e-8)
    work["_coupon_order_count_valid"] = count_valid
    work["쿠폰 사용 주문건수"] = used.where(count_valid, float("nan"))
    work["쿠폰 미사용 주문건수"] = (orders - used).where(count_valid, float("nan"))

    price_col = _coupon_find_column(work, ["멤버십혜택가", "멤버십 혜택가"])
    if price_col is not None:
        price_text = (
            work[price_col].astype(str).str.replace(",", "", regex=False)
            .str.replace("원", "", regex=False).str.strip()
            .replace({"": None, "-": None, "nan": None, "None": None, "<NA>": None})
        )
        price = pd.to_numeric(price_text, errors="coerce")
    else:
        price = pd.Series(float("nan"), index=work.index)

    all_revenue = work["주문금액"].astype(float)
    # 상품별 혜택가와 세 쿠폰 컬럼의 합계를 곱합니다. 쿠폰 할인액은 빼지 않습니다.
    coupon_revenue = (price * used).where(used.ne(0), 0.0)
    valid = (
        (used >= 0) & (all_revenue >= 0)
        & (used.eq(0) | price.ge(0))
        & coupon_revenue.notna()
    )
    # 계산 결과가 주문금액보다 크더라도 임의로 자르거나 0으로 바꾸지 않습니다.
    # 사용자가 요청한 원본 주문금액 - 쿠폰 사용 주문금액을 그대로 보여줍니다.
    work["_coupon_revenue_valid"] = valid
    work["_coupon_revenue_estimated"] = True
    work["쿠폰 사용 주문금액"] = coupon_revenue.where(valid, float("nan"))
    work["쿠폰 미사용 주문금액"] = (all_revenue - coupon_revenue).where(valid, float("nan"))
    return work, missing, None


def _coupon_dashboard_aggregate(work: pd.DataFrame, dimensions: list[str]) -> pd.DataFrame:
    """Weighted ratios from additive numerators/denominators, with full-data checks."""
    if work is None or work.empty:
        return pd.DataFrame()
    summary = work.groupby(dimensions, dropna=False, as_index=False).agg(
        상품수=("_coupon_product_key", "nunique"),
        주문건수=("주문건수", "sum"),
        주문금액=("주문금액", "sum"),
        오천원적용=("5천원 적용", "sum"),
        삼천원적용=("3천원 적용", "sum"),
        기타적용=("그 외 적용", "sum"),
        쿠폰적용건수=("쿠폰 적용 합계", "sum"),
        쿠폰사용금액=("쿠폰 사용 주문금액", "sum"),
        쿠폰미사용금액=("쿠폰 미사용 주문금액", "sum"),
        금액유효행수=("_coupon_revenue_valid", "sum"),
        건수유효행수=("_coupon_order_count_valid", "sum"),
        행수=("_coupon_product_key", "size"),
    )
    # Pandas sum() otherwise treats all-NaN revenue as zero, which is misleading.
    revenue_ok = summary["금액유효행수"] == summary["행수"]
    count_ok = summary["건수유효행수"] == summary["행수"]
    summary["쿠폰 사용 주문금액"] = summary["쿠폰사용금액"].where(revenue_ok, float('nan'))
    summary["쿠폰 미사용 주문금액"] = summary["쿠폰미사용금액"].where(revenue_ok, float('nan'))
    summary["쿠폰 사용 주문건수"] = summary["쿠폰적용건수"].where(count_ok, float('nan'))
    summary["쿠폰 미사용 주문건수"] = (summary["주문건수"] - summary["쿠폰적용건수"]).where(count_ok, float('nan'))
    summary["쿠폰 사용률"] = (
        summary["쿠폰 사용 주문건수"] / summary["주문건수"].replace(0, float('nan')) * 100
    )
    summary["쿠폰 매출 비중"] = (
        summary["쿠폰 사용 주문금액"] / summary["주문금액"].replace(0, float('nan')) * 100
    )
    for count_col, share_col in [
        ("오천원적용", "5천원 비중"),
        ("삼천원적용", "3천원 비중"),
        ("기타적용", "그 외 비중"),
    ]:
        summary[share_col] = (
            summary[count_col] / summary["쿠폰적용건수"].replace(0, float('nan')) * 100
        )
    return summary


def _coupon_dashboard_display(summary: pd.DataFrame, first: list[str], *, products: bool = False) -> pd.DataFrame:
    if summary is None or summary.empty:
        return pd.DataFrame()
    out = summary.rename(columns={
        "오천원적용": "5천원 적용", "삼천원적용": "3천원 적용", "기타적용": "그 외 적용",
        "쿠폰적용건수": "쿠폰 적용건수",
    }).copy()
    if products:
        order = first + [
            "주문건수", "쿠폰 사용 주문건수", "쿠폰 사용률", "주문금액",
            "쿠폰 사용 주문금액", "쿠폰 미사용 주문금액", "쿠폰 매출 비중",
            "5천원 적용", "3천원 적용", "그 외 적용", "쿠폰 적용건수",
        ]
    else:
        order = first + [
            "주문건수", "쿠폰 사용 주문건수", "쿠폰 미사용 주문건수", "쿠폰 사용률",
            "주문금액", "쿠폰 사용 주문금액", "쿠폰 미사용 주문금액", "쿠폰 매출 비중",
            "5천원 적용", "3천원 적용", "그 외 적용", "쿠폰 적용건수",
            "5천원 비중", "3천원 비중", "그 외 비중",
        ]
    return clean_identifier_columns(out[[c for c in order if c in out.columns]])


def _coupon_dashboard_style(view: pd.DataFrame):
    if view is None or view.empty:
        return view
    pct = ["쿠폰 사용률", "쿠폰 매출 비중", "5천원 비중", "3천원 비중", "그 외 비중"]
    columns = [
        "주문건수", "쿠폰 사용 주문건수", "쿠폰 미사용 주문건수",
        "주문금액", "쿠폰 사용 주문금액", "쿠폰 미사용 주문금액",
        "5천원 적용", "3천원 적용", "그 외 적용", "쿠폰 적용건수",
    ]
    fmt = {k: "{:,.0f}" for k in columns if k in view.columns}
    fmt.update({k: "{:.1f}%" for k in pct if k in view.columns})
    return view.style.format(fmt, na_rep="—")


def _coupon_dashboard_chart(summary: pd.DataFrame, labels: list[str], *, estimated: bool = False):
    """사용금액이 있으면 매출 분할, 없으면 쿠폰 건수 그래프를 표시합니다."""
    fig = go.Figure()
    have_revenue = summary["쿠폰 사용 주문금액"].notna().any()
    if have_revenue:
        for column, name, color in [
            ("쿠폰 사용 주문금액", "쿠폰 사용 주문금액", "#2F6FEC"),
            ("쿠폰 미사용 주문금액", "쿠폰 미사용 주문금액", "#94A3B8"),
        ]:
            fig.add_trace(go.Bar(
                name=name, x=labels, y=summary[column], marker_color=color,
                hovertemplate="%{x}<br>" + name + ": %{y:,.0f}원<extra></extra>",
            ))
        y_title = "주문금액 (원)"
        title = "쿠폰 사용·미사용 주문금액" + (" (혜택가 기준)" if estimated else "")
    else:
        for column, name, color in [
            ("오천원적용", "5천원 쿠폰", "#2F6FEC"),
            ("삼천원적용", "3천원 쿠폰", "#EF4770"),
            ("기타적용", "기타 쿠폰", "#9340D1"),
        ]:
            fig.add_trace(go.Bar(
                name=name, x=labels, y=summary[column], marker_color=color,
                hovertemplate="%{x}<br>" + name + ": %{y:,.0f}건<extra></extra>",
            ))
        y_title = "쿠폰 적용건수 (건)"
        title = "쿠폰 유형별 사용 현황 · 매출 분리 데이터 미제공"
    fig.update_layout(
        title=dict(text=title, x=0.5, font=dict(size=15)),
        barmode="stack", height=330, margin=dict(l=12, r=12, t=55, b=26),
        plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
        yaxis=dict(title=y_title, gridcolor="#EEF1F6", tickformat=","),
        xaxis=dict(title=None, type="category"),
        legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="right", x=1),
        hovermode="x unified",
    )
    return fig, have_revenue


_menu_options = [
    "홈", "일일실적", "주간실적", "월간실적", "쿠폰사용현황", "실적요인분석",
    "상품구성비교", "상품구분", "타겟별베스트상품",
    "타겟분석", "성과비교분석", "SEG분석", "편성 프로그램",
]
_menu_slug_to_name = {
    "home": "홈",
    "daily": "일일실적",
    "weekly": "주간실적",
    "monthly": "월간실적",
    "coupon": "쿠폰사용현황",
    "performance-factor": "실적요인분석",
    "product": "상품구분",
    "target": "타겟분석",
    "target-best": "타겟별베스트상품",
    "product-mix": "상품구성비교",
    "compare": "성과비교분석",
    "seg-effect": "SEG분석",
    "planning": "편성 프로그램",
}
_menu_name_to_slug = {v: k for k, v in _menu_slug_to_name.items()}

_menu_groups = [
    ("성과 현황", [
        ("홈", "홈"),
        ("일일실적", "일일실적"),
        ("주간실적", "주간실적"),
        ("월간실적", "월간실적"),
        ("쿠폰 사용 현황", "쿠폰사용현황"),
        ("실적 요인 분석", "실적요인분석"),
        ("성과 비교 분석", "성과비교분석"),
    ]),
    ("상품 분석", [
        ("상품별 성과", "상품구분"),
        ("타겟별 베스트", "타겟별베스트상품"),
    ]),
    ("타겟 분석", [
        ("SEG 전후 비교", "SEG분석"),
    ]),
    ("운영", [
        ("편성 프로그램", "편성 프로그램"),
    ]),
]


def _set_dashboard_active_menu(internal_name: str):
    """메뉴 클릭 콜백: 다음 화면 실행 전에 메뉴와 URL을 한 번에 갱신합니다."""
    if internal_name not in _menu_options:
        return
    st.session_state.dashboard_active_menu = internal_name
    try:
        st.query_params["menu"] = _menu_name_to_slug.get(internal_name, "home")
    except Exception:
        pass

_query_menu = _get_query_param("menu").strip().lower()
# 기존 단독 메뉴 URL은 통합 성과 비교 분석 메뉴로 연결하고 탭 위치를 유지합니다.
if _query_menu in {"product-mix", "target"}:
    st.session_state["compare_analysis_view"] = (
        "상품 편성 분석" if _query_menu == "product-mix" else "타겟 성과 분석"
    )
    _query_menu = "compare"
if _query_menu == "monthly-v2":  # 이전 월간 V2 공유 URL은 통합 월간 메뉴로 연결
    _query_menu = "monthly"
_query_menu_name = _menu_slug_to_name.get(_query_menu, "홈")
if _query_menu in _menu_slug_to_name:
    st.session_state.dashboard_active_menu = _query_menu_name
elif st.session_state.get("dashboard_active_menu") not in _menu_options:
    st.session_state.dashboard_active_menu = "홈"

menu = st.session_state.dashboard_active_menu
st.sidebar.markdown(
    '<div class="sidebar-navigation-title">메뉴</div>',
    unsafe_allow_html=True,
)
for _group_index, (_group_title, _group_items) in enumerate(_menu_groups):
    st.sidebar.markdown(
        f'<div class="sidebar-menu-group-title">{_group_title}</div>',
        unsafe_allow_html=True,
    )
    for _display_name, _internal_name in _group_items:
        st.sidebar.button(
            _display_name,
            key=f"dashboard_nav_{_menu_name_to_slug.get(_internal_name, _internal_name)}",
            use_container_width=True,
            type="primary" if menu == _internal_name else "secondary",
            on_click=_set_dashboard_active_menu,
            args=(_internal_name,),
        )
    if _group_index < len(_menu_groups) - 1:
        st.sidebar.markdown(
            '<div class="sidebar-menu-divider"></div>',
            unsafe_allow_html=True,
        )

# 현재 메뉴를 URL에 반영하여 주소를 그대로 공유하면 해당 메뉴로 직접 진입.
try:
    st.query_params["menu"] = _menu_name_to_slug.get(menu, "home")
except Exception:
    pass

# 메뉴별로 사용하지 않는 세부 query param은 정리
try:
    if menu not in {"주간실적", "월간실적"} and "year" in st.query_params:
        del st.query_params["year"]
    if menu != "주간실적" and "week" in st.query_params:
        del st.query_params["week"]
    if menu not in {"월간실적"} and "month" in st.query_params:
        del st.query_params["month"]
    if menu not in {"월간실적"} and "send_type" in st.query_params:
        del st.query_params["send_type"]
    if menu != "일일실적" and "date" in st.query_params:
        del st.query_params["date"]
    if menu not in {"상품구성비교", "성과비교분석"} and "mix_month" in st.query_params:
        del st.query_params["mix_month"]
    if menu not in {"상품구성비교", "성과비교분석"} and "mix_type" in st.query_params:
        del st.query_params["mix_type"]
    if menu not in {"상품구성비교", "성과비교분석"} and "mix_view" in st.query_params:
        del st.query_params["mix_view"]
    if menu not in {"상품구성비교", "성과비교분석"} and "mix_start" in st.query_params:
        del st.query_params["mix_start"]
    if menu not in {"상품구성비교", "성과비교분석"} and "mix_end" in st.query_params:
        del st.query_params["mix_end"]
except Exception:
    pass


# 통합 성과 비교 분석: 상품 편성 분석(왼쪽) / 타겟 성과 분석(오른쪽).
# 각 탭은 기간 전체/월별/주차별 11개 실적+6개 상품 구성 지표를 한 표에서 확인합니다.
if menu == "성과비교분석":
    st.markdown('<div class="section-title">성과 비교 분석</div>', unsafe_allow_html=True)
    st.caption("조회 기간·발송 유형·조회 단위를 공통으로 적용하고, 17개 실적·상품 구성 지표를 한 번에 비교합니다.")

    if "compare_analysis_view" not in st.session_state:
        st.session_state["compare_analysis_view"] = "상품 편성 분석"
    compare_analysis = st.radio(
        "분석 기준", ["상품 편성 분석", "타겟 성과 분석"],
        horizontal=True, key="compare_analysis_view",
    )

    _compare_dates = []
    for _source in (products, sends):
        if isinstance(_source, pd.DataFrame) and "_date" in _source.columns:
            _valid_dates = pd.to_datetime(_source["_date"], errors="coerce").dropna()
            if not _valid_dates.empty:
                _compare_dates.extend([_valid_dates.min().date(), _valid_dates.max().date()])
    if not _compare_dates:
        st.info("분석할 상품·발송 데이터가 없습니다.")
    else:
        _compare_min, _compare_max = min(_compare_dates), max(_compare_dates)
        for _date_key, _default in (("compare17_start", _compare_min), ("compare17_end", _compare_max)):
            if _date_key in st.session_state:
                _old_date = st.session_state[_date_key]
                if not hasattr(_old_date, "year") or not (_compare_min <= _old_date <= _compare_max):
                    st.session_state[_date_key] = _default

        _compare_date_cols = st.columns([1.1, 1.1, 2.0], gap="medium")
        with _compare_date_cols[0]:
            compare_start = st.date_input(
                "조회 기간 · 시작일", value=_compare_min, min_value=_compare_min,
                max_value=_compare_max, format="YYYY-MM-DD", key="compare17_start",
            )
        with _compare_date_cols[1]:
            compare_end = st.date_input(
                "조회 기간 · 종료일", value=_compare_max, min_value=_compare_min,
                max_value=_compare_max, format="YYYY-MM-DD", key="compare17_end",
            )
        with _compare_date_cols[2]:
            compare_channel = st.radio(
                "발송 유형", ["전체", "MMS", "RCS"],
                horizontal=True, key="compare17_channel",
            )
        compare_unit = st.radio(
            "조회 단위", ["기간 전체", "월별", "주차별"],
            index=1, horizontal=True, key="compare17_unit",
        )

        if compare_start > compare_end:
            st.warning("조회 시작일은 종료일보다 늦을 수 없습니다.")
        else:
            _compare_version = st.session_state.get("data_version") or (
                f"{id(products)}:{len(products)}:{id(sends)}:{len(sends)}"
            )
            compare_view = _menu_cache_get(
                "compare_17_metrics_single_table_v1",
                (str(_compare_version), str(compare_start), str(compare_end),
                 compare_channel, compare_unit, compare_analysis),
                lambda: _build_comparison17_table(
                    products, sends, compare_start, compare_end,
                    compare_channel, compare_unit, compare_analysis,
                ),
                max_entries=12,
            )
            st.markdown(
                f'<div class="subsection-title">{_html.escape(compare_analysis)} · '
                f'{_html.escape(compare_unit)} 전체 지표</div>',
                unsafe_allow_html=True,
            )
            st.caption("총 17개 지표 · 객단가 오른쪽에 상품 구성 6개 항목 · 가로 스크롤 시 기간과 타겟 열 고정")
            st.markdown(_comparison17_html(compare_view), unsafe_allow_html=True)
            st.caption(
                "상품 구성 6개 지표는 상품 원본 행 기준 개수·비중이며, "
                "유사신규 / 신규(타겟)은 두 원본 구분값을 합산합니다. "
                "최저가 미확보·300만원 이상·100만원 미만은 서로 중복될 수 있습니다. "
                "주차는 월요일 시작 기준입니다."
            )
            # 기존 화면에 있던 심화 정보는 삭제하지 않고 요청할 때만 아래에 표시.
            if st.checkbox("기존 상세 분석표 펼쳐보기", value=False, key="compare17_show_legacy"):
                st.divider()
                st.caption("기존 월·주차별 비교표와 타겟별 순위·상세 분석을 추가로 확인합니다.")
                menu = "상품구성비교" if compare_analysis == "상품 편성 분석" else "타겟분석"
    if menu == "성과비교분석":
        # 기존 별도 화면의 중복 표는 기본 화면에 표시하지 않습니다.
        menu = "성과비교분석_완료"

# ─────────────────────────────────────────────────────────────────────────────
# 홈
# ─────────────────────────────────────────────────────────────────────────────
if menu == "홈":
    st.markdown('<div class="section-title">홈 · 기간별 실적</div>', unsafe_allow_html=True)
    st.caption("🔗 현재 브라우저 주소를 그대로 공유하면 홈 화면으로 바로 연결됩니다.")

    home_date_series = sends["_date"] if "_date" in sends.columns else pd.Series(dtype="datetime64[ns]")
    home_valid_dates = pd.to_datetime(home_date_series, errors="coerce").dropna()
    if home_valid_dates.empty:
        home_data_min = datetime.now().date()
        home_data_max = home_data_min
    else:
        home_data_min = home_valid_dates.min().date()
        home_data_max = home_valid_dates.max().date()

    # 분석 조건 달력은 데이터 범위에 더해 2026년 전체를 반드시 열어둡니다.
    # 데이터가 다른 연도까지 이어져 있으면 해당 연도 범위도 함께 유지합니다.
    home_calendar_year_min = min(home_data_min.year, 2026, datetime.now().year)
    home_calendar_year_max = max(home_data_max.year, 2026, datetime.now().year)
    home_calendar_min = datetime(home_calendar_year_min, 1, 1).date()
    home_calendar_max = datetime(home_calendar_year_max, 12, 31).date()

    default_draft, default_applied = _home_analysis_default_state(home_data_min, home_data_max)
    if "home_analysis_draft" not in st.session_state:
        st.session_state.home_analysis_draft = default_draft
    if "home_analysis_applied" not in st.session_state:
        st.session_state.home_analysis_applied = default_applied

    draft = st.session_state.home_analysis_draft
    applied = st.session_state.home_analysis_applied

    # 저장된 분석 날짜는 달력 허용 범위 안에서만 보정합니다.
    def _home_clamp_date(value, fallback):
        parsed = pd.to_datetime(value, errors="coerce")
        if pd.isna(parsed):
            return fallback
        parsed_date = parsed.date()
        return min(max(parsed_date, home_calendar_min), home_calendar_max)

    draft["base_start"] = _home_clamp_date(draft.get("base_start"), home_data_min)
    draft["base_end"] = _home_clamp_date(draft.get("base_end"), home_data_max)
    applied["base_start"] = _home_clamp_date(applied.get("base_start"), home_data_min)
    applied["base_end"] = _home_clamp_date(applied.get("base_end"), home_data_max)
    for state in (draft, applied):
        state.setdefault("send_type", "전체")
        state.setdefault("include_ranges", [{"id": 1, "start": home_data_min, "end": home_data_max}])
        state.setdefault("exclude_ranges", [{
            "id": 1, "start": home_data_min, "end": home_data_min,
            "reason_type": "사유 없음", "reason_detail": "", "reason": "",
        }])
        for item in state["include_ranges"]:
            item["start"] = _home_clamp_date(item.get("start"), home_data_min)
            item["end"] = _home_clamp_date(item.get("end"), home_data_max)
        for item in state["exclude_ranges"]:
            item["start"] = _home_clamp_date(item.get("start"), home_data_min)
            item["end"] = _home_clamp_date(item.get("end"), home_data_min)
            existing_reason = str(item.get("reason", "") or "").strip()
            existing_type = str(item.get("reason_type", "") or "").strip()
            known_reasons = {"사유 없음", "보답프로그램", "기획전", "AI TEST", "시즌 제외", "데이터 이상", "기타"}
            if existing_type not in known_reasons:
                if existing_reason in known_reasons - {"사유 없음", "기타"}:
                    existing_type = existing_reason
                elif existing_reason:
                    existing_type = "기타"
                else:
                    existing_type = "사유 없음"
            item["reason_type"] = existing_type
            item.setdefault("reason_detail", existing_reason if existing_type == "기타" else "")
            item["reason"] = item.get("reason_detail", "").strip() if existing_type == "기타" else ("" if existing_type == "사유 없음" else existing_type)

    st.markdown('<div class="section-title">📊 분석 조건 설정</div>', unsafe_allow_html=True)

    notice = st.session_state.pop("home_analysis_notice", None)
    if notice:
        st.success(notice)

    applied_is_custom = (
        applied.get("mode", "전체") != "전체"
        or applied.get("send_type", "전체") != "전체"
        or applied.get("base_start") != home_data_min
        or applied.get("base_end") != home_data_max
    )
    if applied_is_custom:
        applied_parts = [str(applied.get("mode", "전체"))]
        if applied.get("send_type", "전체") != "전체":
            applied_parts.append(f"발송 유형 {applied.get('send_type')}")
        if applied.get("mode") in {"포함구간", "포함 + 제외"}:
            applied_parts.append(f"포함 {len(applied.get('include_ranges', []))}개")
        if applied.get("mode") in {"제외구간", "포함 + 제외"}:
            applied_parts.append(f"제외 {len(applied.get('exclude_ranges', []))}개")
        st.markdown(
            "<div style='display:inline-block;padding:5px 10px;margin-bottom:8px;"
            "border:1px solid #cfe0ff;border-radius:999px;background:#eef4ff;"
            "font-size:0.86rem;color:#2f6fec;font-weight:700;'>"
            f"📊 분석 조건 적용 중 · {' / '.join(applied_parts)}</div>",
            unsafe_allow_html=True,
        )

    analysis_modes = ["전체", "포함구간", "제외구간", "포함 + 제외"]
    current_mode = draft.get("mode", "전체")
    if current_mode not in analysis_modes:
        current_mode = "전체"
    send_type_options = ["전체", "MMS", "RCS"]
    current_send_type = str(draft.get("send_type", "전체"))
    if current_send_type not in send_type_options:
        current_send_type = "전체"
    analysis_mode_col, send_type_col = st.columns([1.6, 1.0], gap="large")
    with analysis_mode_col:
        draft["mode"] = st.radio(
            "📌 분석 방식",
            analysis_modes,
            index=analysis_modes.index(current_mode),
            horizontal=True,
            key="home_analysis_mode",
        )
    with send_type_col:
        draft["send_type"] = st.radio(
            "📨 발송 유형",
            send_type_options,
            index=send_type_options.index(current_send_type),
            horizontal=True,
            key="home_analysis_send_type",
        )

    st.markdown("**📅 조회 기간**")
    base_col1, base_sep, base_col2, apply_col, reset_col = st.columns(
        [1.35, 0.09, 1.35, 0.64, 0.64], gap="small", vertical_alignment="bottom",
    )
    with base_col1:
        draft["base_start"] = st.date_input(
            "기본 시작일",
            value=draft.get("base_start", home_data_min),
            min_value=home_calendar_min,
            max_value=home_calendar_max,
            format="YYYY-MM-DD",
            key="home_analysis_base_start",
            label_visibility="collapsed",
        )
    with base_sep:
        st.markdown("<div style='text-align:center;padding-bottom:9px;'>~</div>", unsafe_allow_html=True)
    with base_col2:
        draft["base_end"] = st.date_input(
            "기본 종료일",
            value=draft.get("base_end", home_data_max),
            min_value=home_calendar_min,
            max_value=home_calendar_max,
            format="YYYY-MM-DD",
            key="home_analysis_base_end",
            label_visibility="collapsed",
        )
    base_invalid = draft["base_start"] > draft["base_end"]
    with apply_col:
        apply_clicked = st.button(
            "✔ 적용", key="home_analysis_apply", use_container_width=True,
            disabled=base_invalid,
        )
    with reset_col:
        reset_clicked = st.button(
            "↺ 초기화", key="home_analysis_reset", use_container_width=True,
        )
    if base_invalid:
        st.warning("기본 기간의 시작일은 종료일보다 늦을 수 없습니다.")

    include_ranges = draft["include_ranges"]
    exclude_ranges = draft["exclude_ranges"]

    if draft["mode"] in {"포함구간", "포함 + 제외"}:
        include_summary = _home_analysis_range_summary(include_ranges)
        with st.expander(f"📂 포함구간 ({len(include_ranges)}) · {include_summary}", expanded=False):
            delete_include_id = None
            for idx, item in enumerate(include_ranges, start=1):
                row = st.columns([0.14, 1, 0.08, 1, 0.34])
                row[0].markdown(f"**{idx}**")
                item["start"] = row[1].date_input(
                    f"포함 시작일 {idx}", value=item["start"],
                    min_value=home_calendar_min, max_value=home_calendar_max,
                    format="YYYY-MM-DD", key=f"home_inc_start_{item['id']}",
                    label_visibility="collapsed",
                )
                row[2].markdown("<div style='text-align:center;padding-top:8px;'>~</div>", unsafe_allow_html=True)
                item["end"] = row[3].date_input(
                    f"포함 종료일 {idx}", value=item["end"],
                    min_value=home_calendar_min, max_value=home_calendar_max,
                    format="YYYY-MM-DD", key=f"home_inc_end_{item['id']}",
                    label_visibility="collapsed",
                )
                if row[4].button(
                    "삭제", key=f"home_inc_del_{item['id']}",
                    use_container_width=True, disabled=len(include_ranges) <= 1,
                ):
                    delete_include_id = item["id"]
            if delete_include_id is not None:
                draft["include_ranges"] = [x for x in include_ranges if x["id"] != delete_include_id]
                st.rerun()
            if st.button("＋ 포함구간 추가", key="home_inc_add", use_container_width=True):
                new_id = draft["next_include_id"]
                draft["next_include_id"] += 1
                draft["include_ranges"].append({
                    "id": new_id,
                    "start": draft["base_start"],
                    "end": draft["base_start"],
                })
                st.rerun()
            valid_include_count, invalid_include_count = _home_analysis_valid_range_count(draft["include_ranges"])
            if valid_include_count == 0:
                st.warning("적용 가능한 포함구간이 없습니다.")
            if invalid_include_count:
                st.warning(f"시작일이 종료일보다 늦은 포함구간 {invalid_include_count}개는 적용에서 제외됩니다.")

    if draft["mode"] in {"제외구간", "포함 + 제외"}:
        exclude_summary = _home_analysis_range_summary(exclude_ranges, include_reason=True)
        reason_options = ["사유 없음", "보답프로그램", "기획전", "AI TEST", "시즌 제외", "데이터 이상", "기타"]
        with st.expander(f"📂 제외구간 ({len(exclude_ranges)}) · {exclude_summary}", expanded=False):
            delete_exclude_id = None
            for idx, item in enumerate(exclude_ranges, start=1):
                row = st.columns([0.12, 0.84, 0.06, 0.84, 0.92, 0.92, 0.3])
                row[0].markdown(f"**{idx}**")
                item["start"] = row[1].date_input(
                    f"제외 시작일 {idx}", value=item["start"],
                    min_value=home_calendar_min, max_value=home_calendar_max,
                    format="YYYY-MM-DD", key=f"home_exc_start_{item['id']}",
                    label_visibility="collapsed",
                )
                row[2].markdown("<div style='text-align:center;padding-top:8px;'>~</div>", unsafe_allow_html=True)
                item["end"] = row[3].date_input(
                    f"제외 종료일 {idx}", value=item["end"],
                    min_value=home_calendar_min, max_value=home_calendar_max,
                    format="YYYY-MM-DD", key=f"home_exc_end_{item['id']}",
                    label_visibility="collapsed",
                )
                current_reason_type = item.get("reason_type", "사유 없음")
                if current_reason_type not in reason_options:
                    current_reason_type = "기타" if item.get("reason") else "사유 없음"
                item["reason_type"] = row[4].selectbox(
                    f"제외 사유 {idx}", reason_options,
                    index=reason_options.index(current_reason_type),
                    key=f"home_exc_reason_type_{item['id']}",
                    label_visibility="collapsed",
                )
                if item["reason_type"] == "기타":
                    item["reason_detail"] = row[5].text_input(
                        f"기타 사유 {idx}", value=item.get("reason_detail", ""),
                        placeholder="직접 입력", key=f"home_exc_reason_detail_{item['id']}",
                        label_visibility="collapsed",
                    )
                    item["reason"] = item["reason_detail"].strip()
                else:
                    row[5].markdown("<div style='height:38px;'></div>", unsafe_allow_html=True)
                    item["reason_detail"] = item.get("reason_detail", "")
                    item["reason"] = "" if item["reason_type"] == "사유 없음" else item["reason_type"]
                if row[6].button(
                    "삭제", key=f"home_exc_del_{item['id']}",
                    use_container_width=True, disabled=len(exclude_ranges) <= 1,
                ):
                    delete_exclude_id = item["id"]
            if delete_exclude_id is not None:
                draft["exclude_ranges"] = [x for x in exclude_ranges if x["id"] != delete_exclude_id]
                st.rerun()
            if st.button("＋ 제외구간 추가", key="home_exc_add", use_container_width=True):
                new_id = draft["next_exclude_id"]
                draft["next_exclude_id"] += 1
                draft["exclude_ranges"].append({
                    "id": new_id,
                    "start": draft["base_start"],
                    "end": draft["base_start"],
                    "reason_type": "사유 없음",
                    "reason_detail": "",
                    "reason": "",
                })
                st.rerun()
            _, invalid_exclude_count = _home_analysis_valid_range_count(draft["exclude_ranges"])
            if invalid_exclude_count:
                st.warning(f"시작일이 종료일보다 늦은 제외구간 {invalid_exclude_count}개는 적용에서 제외됩니다.")

    preview_df = apply_home_analysis_date_filter(
        sends, draft["mode"], draft["base_start"], draft["base_end"],
        draft["include_ranges"], draft["exclude_ranges"],
    ) if not base_invalid else sends.iloc[0:0].copy()
    preview_df = apply_home_send_type_filter(preview_df, draft["send_type"])
    preview_days = int(pd.to_datetime(preview_df["_date"], errors="coerce").dt.normalize().nunique()) if not preview_df.empty else 0

    if preview_days == 0 and not base_invalid:
        st.warning("현재 조건에 해당하는 데이터가 없어 적용할 수 없습니다.")

    if reset_clicked:
        reset_draft, reset_applied = _home_analysis_default_state(home_data_min, home_data_max)
        st.session_state.home_analysis_draft = reset_draft
        st.session_state.home_analysis_applied = reset_applied
        widget_keys = [
            key for key in list(st.session_state.keys())
            if key in {
                "home_analysis_mode", "home_analysis_send_type",
                "home_analysis_base_start", "home_analysis_base_end",
            }
            or key.startswith("home_inc_")
            or key.startswith("home_exc_")
        ]
        for key in widget_keys:
            del st.session_state[key]
        st.session_state.home_analysis_notice = "Home 분석 조건을 초기화했습니다."
        st.rerun()

    if apply_clicked and not base_invalid and preview_days > 0:
        st.session_state.home_analysis_applied = {
            "mode": draft["mode"],
            "send_type": draft["send_type"],
            "base_start": draft["base_start"],
            "base_end": draft["base_end"],
            "include_ranges": [dict(x) for x in draft["include_ranges"]],
            "exclude_ranges": [dict(x) for x in draft["exclude_ranges"]],
        }
        st.session_state.home_analysis_notice = "Home 분석 조건을 적용했습니다."
        st.rerun()

    applied = st.session_state.home_analysis_applied
    home_applied_sends = apply_home_analysis_date_filter(
        sends,
        applied["mode"],
        applied["base_start"],
        applied["base_end"],
        applied["include_ranges"],
        applied["exclude_ranges"],
    )
    home_applied_sends = apply_home_send_type_filter(
        home_applied_sends, applied.get("send_type", "전체")
    )
    home_aggregate_key = (
        str(applied.get("mode", "전체")),
        str(applied.get("send_type", "전체")),
        str(applied.get("base_start", "")),
        str(applied.get("base_end", "")),
        _range_signature(applied.get("include_ranges", [])),
        _range_signature(applied.get("exclude_ranges", []), include_reason=True),
    )
    monthly_all, weekly_all = _menu_cache_get(
        "home_applied_aggregates_v4",
        home_aggregate_key,
        lambda: _build_home_aggregate_bundle(
            sends,
            products,
            applied["mode"],
            applied.get("send_type", "전체"),
            applied["base_start"],
            applied["base_end"],
            applied["include_ranges"],
            applied["exclude_ranges"],
        ),
        max_entries=8,
    )

    # 월간 기간 필터
    c1, c2, c3 = st.columns([1.2, 1.2, 1.2])
    with c1:
        month_option = st.selectbox("조회 기간", ["전체", "최근 3개월", "최근 6개월", "최근 12개월", "직접 선택"])
    month_labels = monthly_all["_label"].astype(str).tolist() if not monthly_all.empty else []
    start_month = end_month = None
    if month_option == "직접 선택" and month_labels:
        with c2:
            start_month = st.selectbox("시작월", month_labels, index=0)
        with c3:
            end_month = st.selectbox("종료월", month_labels, index=len(month_labels)-1)

    monthly = filter_monthly_period(monthly_all, month_option, start_month, end_month)
    weekly = weekly_all.copy()

    # KPI: 월간 조회기간에 포함된 모든 행을 합산해 홈 상단 카드를 계산합니다.
    # 기존처럼 마지막 월 1개 값만 표시하지 않고, 표의 총합계와 같은 기준을 사용합니다.
    def _home_total_metrics(period_df: pd.DataFrame) -> dict:
        if period_df is None or period_df.empty:
            return {}
        sent = float(pd.to_numeric(period_df.get("발송건수", 0), errors="coerce").fillna(0).sum())
        clicks = float(pd.to_numeric(period_df.get("클릭수", 0), errors="coerce").fillna(0).sum())
        orders = float(pd.to_numeric(period_df.get("주문건수", 0), errors="coerce").fillna(0).sum())
        amount = float(pd.to_numeric(period_df.get("주문금액", 0), errors="coerce").fillna(0).sum())
        send_runs = float(pd.to_numeric(period_df.get("발송횟수", 0), errors="coerce").fillna(0).sum())
        return {
            "주문금액": amount,
            "발송건수": sent,
            "CTR": (clicks / sent) if sent else 0.0,
            "클릭 CVR": (orders / clicks) if clicks else 0.0,
            "SPM": (amount / sent) if sent else 0.0,
            "발송당매출": (amount / send_runs) if send_runs else 0.0,
        }

    def _home_total_delta(current_value: float, previous_value: float, pp: bool = False) -> str:
        if previous_value is None or pd.isna(previous_value):
            return "-"
        if pp:
            return change_label(float(current_value) - float(previous_value), pp=True)
        if float(previous_value) == 0:
            return "-"
        return change_label((float(current_value) - float(previous_value)) / abs(float(previous_value)))

    card_df = monthly if not monthly.empty else monthly_all
    if not card_df.empty:
        current_totals = _home_total_metrics(card_df)

        # 현재 선택 월 수와 동일한 개수의 직전 월을 비교기간으로 사용합니다.
        previous_df = monthly_all.iloc[0:0].copy()
        selected_labels = card_df["_label"].astype(str).tolist()
        all_labels = monthly_all["_label"].astype(str).tolist() if not monthly_all.empty else []
        if selected_labels and all_labels and selected_labels[0] in all_labels:
            first_pos = all_labels.index(selected_labels[0])
            period_count = len(selected_labels)
            if first_pos >= period_count:
                previous_df = monthly_all.iloc[first_pos - period_count:first_pos].copy()
        previous_totals = _home_total_metrics(previous_df) if len(previous_df) == len(card_df) else {}

        # 홈 실적 비중: 전체는 MMS+RCS 합계, MMS/RCS는 선택 채널 주문금액입니다.
        # 분모는 발송유형 필터와 무관하게 동일 조회기간 전체 쇼핑라운지 주문금액입니다.
        home_share_type = str(applied.get("send_type", "전체")).strip().upper()
        home_share_channels = ("MMS", "RCS") if home_share_type == "전체" else (home_share_type,)
        home_share_label = "MMS+RCS 실적 비중" if home_share_type == "전체" else f"{home_share_type} 실적 비중"
        selected_months = set(selected_labels)
        selected_send_dates = pd.to_datetime(home_applied_sends.get("_date"), errors="coerce")
        selected_sends_for_share = home_applied_sends.loc[
            selected_send_dates.dt.strftime("%Y-%m").isin(selected_months)
        ].copy() if selected_months and not home_applied_sends.empty else home_applied_sends.iloc[0:0].copy()

        home_applied_overall = apply_home_analysis_date_filter(
            overall_performance,
            applied["mode"],
            applied["base_start"],
            applied["base_end"],
            applied["include_ranges"],
            applied["exclude_ranges"],
        )
        overall_dates_for_share = pd.to_datetime(home_applied_overall.get("_date"), errors="coerce")
        selected_overall_for_share = home_applied_overall.loc[
            overall_dates_for_share.dt.strftime("%Y-%m").isin(selected_months)
        ].copy() if selected_months and not home_applied_overall.empty else home_applied_overall.iloc[0:0].copy()

        send_types_for_share = _weekly_send_type_series(selected_sends_for_share) if not selected_sends_for_share.empty else pd.Series(dtype=str)
        send_amounts_for_share = pd.to_numeric(
            selected_sends_for_share.get("주문금액", pd.Series(0, index=selected_sends_for_share.index)),
            errors="coerce",
        ).fillna(0) if not selected_sends_for_share.empty else pd.Series(dtype=float)
        channel_amount = float(send_amounts_for_share.loc[send_types_for_share.isin(home_share_channels)].sum()) if not selected_sends_for_share.empty else 0.0
        overall_amount = float(pd.to_numeric(
            selected_overall_for_share.get("주문금액", pd.Series(0, index=selected_overall_for_share.index)),
            errors="coerce",
        ).fillna(0).sum()) if not selected_overall_for_share.empty else 0.0
        channel_share = (channel_amount / overall_amount) if overall_amount > 0 else None

        previous_channel_share = None
        if not previous_df.empty:
            previous_months = set(previous_df["_label"].astype(str).tolist())
            prev_send_dates = pd.to_datetime(home_applied_sends.get("_date"), errors="coerce")
            prev_sends = home_applied_sends.loc[
                prev_send_dates.dt.strftime("%Y-%m").isin(previous_months)
            ].copy() if previous_months else home_applied_sends.iloc[0:0].copy()
            prev_overall_dates = pd.to_datetime(home_applied_overall.get("_date"), errors="coerce")
            prev_overall = home_applied_overall.loc[
                prev_overall_dates.dt.strftime("%Y-%m").isin(previous_months)
            ].copy() if previous_months else home_applied_overall.iloc[0:0].copy()
            prev_types = _weekly_send_type_series(prev_sends) if not prev_sends.empty else pd.Series(dtype=str)
            prev_amounts = pd.to_numeric(
                prev_sends.get("주문금액", pd.Series(0, index=prev_sends.index)), errors="coerce"
            ).fillna(0) if not prev_sends.empty else pd.Series(dtype=float)
            prev_channel_amount = float(prev_amounts.loc[prev_types.isin(home_share_channels)].sum()) if not prev_sends.empty else 0.0
            prev_total_amount = float(pd.to_numeric(
                prev_overall.get("주문금액", pd.Series(0, index=prev_overall.index)), errors="coerce"
            ).fillna(0).sum()) if not prev_overall.empty else 0.0
            if prev_total_amount > 0:
                previous_channel_share = prev_channel_amount / prev_total_amount

        # 공통 실적 4개 카드: 전체 선택 시에는 MMS+RCS 합계입니다.
        common_cards = [
            (
                "주문금액",
                f"{fmt_num(current_totals['주문금액'])}원",
                _home_total_delta(current_totals["주문금액"], previous_totals.get("주문금액")),
            ),
            (
                "발송건수",
                fmt_num(current_totals["발송건수"]),
                _home_total_delta(current_totals["발송건수"], previous_totals.get("발송건수")),
            ),
            (
                "1회 주문금액",
                f"{fmt_num(current_totals['발송당매출'])}원",
                _home_total_delta(current_totals["발송당매출"], previous_totals.get("발송당매출")),
            ),
            (
                home_share_label,
                f"{channel_share * 100:.1f}%" if channel_share is not None else "-",
                _home_total_delta(channel_share, previous_channel_share, pp=True)
                if channel_share is not None else "-",
            ),
        ]

        def _render_home_kpi_row(card_items: list[tuple]) -> None:
            cols = st.columns(len(card_items), gap="small")
            for col, (label, value, delta) in zip(cols, card_items):
                col.markdown(
                    f'<div class="metric-card"><div class="metric-label">{label}</div>'
                    f'<div class="metric-value">{value}</div>'
                    f'<div class="metric-delta">이전 동일기간 대비 {delta}</div></div>',
                    unsafe_allow_html=True,
                )

        _render_home_kpi_row(common_cards)

        # 채널별 KPI: 동일 기간·채널별 유니크 클릭수/발송 성공 건수의 합산 비율을 사용합니다.
        # 행별 CTR/CVR 단순평균을 사용하지 않으며, 원본 발송유형을 기준으로 정확히 분리합니다.
        def _home_channel_totals(channel_sends: pd.DataFrame, channel: str) -> dict:
            if channel_sends is None or channel_sends.empty:
                return {}
            only_channel = channel_sends.loc[
                _weekly_send_type_series(channel_sends).eq(channel)
            ].copy()
            if only_channel.empty:
                return {}
            return _home_total_metrics(aggregate_send(only_channel, "Monthly"))

        previous_sends_for_cards = (
            prev_sends if not previous_df.empty else home_applied_sends.iloc[0:0].copy()
        )
        channel_cards = []
        channels_to_show = ("MMS", "RCS") if home_share_type == "전체" else (home_share_type,)
        for channel in channels_to_show:
            channel_totals = _home_channel_totals(selected_sends_for_share, channel)
            prior_channel_totals = _home_channel_totals(previous_sends_for_cards, channel)
            for metric in ("CTR", "클릭 CVR", "SPM"):
                if channel_totals:
                    metric_value = (
                        fmt_pct(channel_totals[metric]) if metric != "SPM"
                        else f"{channel_totals[metric]:.1f}"
                    )
                    metric_delta = _home_total_delta(
                        channel_totals[metric], prior_channel_totals.get(metric),
                        pp=metric != "SPM",
                    )
                else:
                    metric_value = "-"
                    metric_delta = "-"
                channel_cards.append((f"{channel} {metric}", metric_value, metric_delta))

        st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
        _render_home_kpi_row(channel_cards)

    # Home 반응 분포: 분석 조건 적용 후 실제 남은 발송일과 1:1로 동일한 날짜만 사용
    st.markdown('<div class="section-title">반응 분포</div>', unsafe_allow_html=True)
    render_home_material_response_analysis(
        home_applied_sends,
        material_age_raw,
        material_region_raw,
        key_prefix="home_applied_response",
    )

    # 월별 SPM·CTR 그래프와 표
    st.markdown('<div class="section-title">월별 실적</div>', unsafe_allow_html=True)
    if monthly.empty:
        st.info("적용된 분석 조건에 해당하는 월별 데이터가 없습니다.")
    else:
        monthly_spm_col, _, monthly_ctr_col = st.columns([1, 0.08, 1])
        with monthly_spm_col:
            st.plotly_chart(
                trend_chart(monthly, "월별 SPM / 발송대비매출", "#fdbb00", "SPM"),
                use_container_width=True,
                config={"displayModeBar": False},
                key="home_monthly_spm_chart",
            )
        with monthly_ctr_col:
            st.plotly_chart(
                trend_chart(monthly, "월별 CTR / 반응율", "#5b8ff9", "CTR"),
                use_container_width=True,
                config={"displayModeBar": False},
                key="home_monthly_ctr_chart",
            )
        _home_monthly_view = clean_identifier_columns(format_home_table_with_summary(monthly, "Monthly"))
        selectable_dataframe(
            _home_monthly_view,
            key="home_monthly_table",
            use_container_width=True, hide_index=True, height=320,
        )
    st.markdown('<div class="home-section-spacer"></div>', unsafe_allow_html=True)

    # 주간은 상단 분석 조건의 기간을 그대로 사용
    st.markdown('<div class="section-title">주간 실적</div>', unsafe_allow_html=True)
    weekly = weekly_all.copy()
    if weekly.empty:
        st.info("적용된 분석 조건에 해당하는 주간 데이터가 없습니다.")
    else:
        weekly_spm_col, _, weekly_ctr_col = st.columns([1, 0.08, 1])
        with weekly_spm_col:
            st.plotly_chart(
                trend_chart(weekly, "주간 SPM / 발송대비매출", "#70ad47", "SPM"),
                use_container_width=True,
                config={"displayModeBar": False},
                key="home_weekly_spm_chart",
            )
        with weekly_ctr_col:
            st.plotly_chart(
                trend_chart(weekly, "주간 CTR / 반응율", "#8b5cf6", "CTR"),
                use_container_width=True,
                config={"displayModeBar": False},
                key="home_weekly_ctr_chart",
            )
        _home_weekly_view = clean_identifier_columns(format_home_table_with_summary(weekly, "Weekly"))
        selectable_dataframe(
            _home_weekly_view,
            key="home_weekly_table",
            use_container_width=True, hide_index=True, height=360,
        )
    st.markdown('<div class="home-section-spacer"></div>', unsafe_allow_html=True)

    # 일별도 상단 분석 조건의 기간을 그대로 사용
    st.markdown('<div class="section-title">일별 실적</div>', unsafe_allow_html=True)
    daily = _menu_cache_get(
        "home_daily_applied_aggregate_v4",
        home_aggregate_key,
        lambda: aggregate_send(home_applied_sends, "Daily", products),
        max_entries=12,
    )
    if daily.empty:
        st.info("적용된 분석 조건에 해당하는 일별 데이터가 없습니다.")
    else:
        daily_spm_col, _, daily_ctr_col = st.columns([1, 0.08, 1])
        with daily_spm_col:
            st.plotly_chart(
                trend_chart(daily, "일별 SPM / 발송대비매출", "#22a06b", "SPM"),
                use_container_width=True,
                config={"displayModeBar": False},
                key="home_daily_spm_chart",
            )
        with daily_ctr_col:
            st.plotly_chart(
                trend_chart(daily, "일별 CTR / 반응율", "#ef6c8f", "CTR"),
                use_container_width=True,
                config={"displayModeBar": False},
                key="home_daily_ctr_chart",
            )
        _home_daily_view = clean_identifier_columns(format_home_table_with_summary(daily, "Daily"))
        selectable_dataframe(
            _home_daily_view,
            key="home_daily_table",
            use_container_width=True, hide_index=True, height=360,
        )


# ─────────────────────────────────────────────────────────────────────────────
# 일일실적
# ─────────────────────────────────────────────────────────────────────────────
elif menu == "일일실적":
    st.markdown('<div class="section-title">📊 일일실적 분석</div>', unsafe_allow_html=True)
    dates = sorted(products["_date"].dt.date.unique(), reverse=True)

    _query_date_raw = _get_query_param("date").strip()
    try:
        _query_date = pd.to_datetime(_query_date_raw, errors="raise").date() if _query_date_raw else None
    except Exception:
        _query_date = None

    _daily_default_index = dates.index(_query_date) if _query_date in dates else 0
    selected_date = st.selectbox(
        "📅 날짜 선택",
        dates,
        index=_daily_default_index,
        key="daily_selected_date",
    )

    try:
        st.query_params["menu"] = "daily"
        st.query_params["date"] = selected_date.isoformat()
    except Exception:
        pass

    st.caption("🔗 현재 브라우저 주소를 그대로 공유하면 이 날짜의 일일실적으로 바로 연결됩니다.")

    daily_bundle = _menu_cache_get(
        "daily_menu_bundle_v4",
        (str(selected_date),),
        lambda: _build_daily_menu_bundle(products, sends, lowest, selected_date),
        max_entries=10,
    )
    pday = daily_bundle["pday"].copy()
    sday = daily_bundle["sday"].copy()

    if pday.empty and sday.empty:
        st.info("선택한 날짜의 데이터가 없습니다.")
        st.stop()

    # 오전/오후 또는 소재 단위 분석은 선택일 기준 캐시된 결과를 사용
    for section in daily_bundle["sections"]:
        send_row = pd.Series(section["send_row"])
        section_send_rows = section.get("send_rows") or [section["send_row"]]
        send_rows_df = pd.DataFrame(section_send_rows)
        time_value = section["time_value"]
        material = section["material"]
        asset_slot = int(section.get("asset_slot", 1) or 1)
        matched = section["matched"].copy()
        cached_reports = section["reports"]

        display_time = time_value or "-"
        part_title = f"{display_time} · {material}" if material else display_time
        st.markdown(f'<div class="section-title">🕒 {part_title}</div>', unsafe_allow_html=True)

        asset_key = daily_asset_key(selected_date, time_value, slot_index=asset_slot)

        response_bundle = _daily_material_response_bundle(
            selected_date,
            time_value,
            material_age_raw,
            material_region_raw,
        )
        response_summary = response_bundle.get("summary", {})
        response_available = bool(response_bundle.get("available"))

        raw_send_col = first_col(send_rows_df, ["발송 성공 건수", "총 발송 건수"])
        raw_click_col = first_col(send_rows_df, ["클릭 수(uniq)", "클릭 수"])
        raw_send_success = (
            float(pd.to_numeric(send_rows_df[raw_send_col], errors="coerce").fillna(0).sum())
            if raw_send_col else 0.0
        )
        raw_click_uniq = (
            float(pd.to_numeric(send_rows_df[raw_click_col], errors="coerce").fillna(0).sum())
            if raw_click_col else 0.0
        )
        campaign_send_success = float(response_summary.get("success", 0) or 0) if response_available else raw_send_success
        campaign_click_uniq = float(response_summary.get("uniq", 0) or 0) if response_available else raw_click_uniq
        campaign_uctr = float(response_summary.get("uctr", 0) or 0) if response_available else (campaign_click_uniq / campaign_send_success if campaign_send_success else 0.0)

        if matched.empty:
            campaign_orders = _factor_numeric_sum(send_rows_df, "주문건수")
            campaign_qty = _factor_numeric_sum(send_rows_df, "주문수량")
            campaign_amount = _factor_numeric_sum(send_rows_df, "주문금액")
        else:
            campaign_orders = float(pd.to_numeric(matched["주문건수"], errors="coerce").fillna(0).sum()) if "주문건수" in matched.columns else 0.0
            campaign_qty = float(pd.to_numeric(matched["주문수량"], errors="coerce").fillna(0).sum()) if "주문수량" in matched.columns else 0.0
            campaign_amount = float(pd.to_numeric(matched["주문금액"], errors="coerce").fillna(0).sum()) if "주문금액" in matched.columns else 0.0

        campaign_cvr = campaign_orders / campaign_click_uniq if campaign_click_uniq else 0.0
        campaign_spm = campaign_amount / campaign_send_success if campaign_send_success else 0.0
        campaign_cards = [
            ("주문건수", f"{int(campaign_orders):,}건"),
            ("주문수량", f"{int(campaign_qty):,}개"),
            ("주문금액", f"{int(campaign_amount):,}원"),
            ("발송성공건수", f"{int(campaign_send_success):,}건"),
            ("클릭수(Uniq)", f"{int(campaign_click_uniq):,}건"),
            ("CTR(Uniq)", f"{campaign_uctr*100:.1f}%"),
            ("CVR", f"{campaign_cvr*100:.1f}%"),
            ("SPM", f"{campaign_spm:.1f}"),
        ]
        campaign_cards_html = "".join(
            f'<div class="metric-card"><div class="metric-label">{label}</div>'
            f'<div class="metric-value">{value}</div></div>'
            for label, value in campaign_cards
        )
        st.markdown(f'<div class="daily-campaign-kpi-grid">{campaign_cards_html}</div>', unsafe_allow_html=True)

        image_paths = find_daily_images(asset_key)
        daily_messages = extract_daily_send_message_bundle(
            messages, matched, send_rows_df, selected_date, time_value, material,
        )

        st.markdown('<div class="subsection-title">발송 소재</div>', unsafe_allow_html=True)

        import html

        image_state_key = (
            f"daily_image_index_{selected_date}_{asset_slot}_"
            f"{hashlib.md5(f'{time_value}|{material}'.encode('utf-8')).hexdigest()[:8]}"
        )
        image_count = len(image_paths)
        message_count = len(daily_send_message_pages(daily_messages))
        message_state_key = f"{image_state_key}_message"

        current_image_index = int(st.session_state.get(image_state_key, 0) or 0)
        if image_count <= 0 or current_image_index < 0 or current_image_index >= image_count:
            current_image_index = 0
        st.session_state[image_state_key] = current_image_index

        current_message_index = int(st.session_state.get(
            message_state_key,
            daily_message_index_for_image(daily_messages, current_image_index, image_count),
        ) or 0)
        if message_count <= 0 or current_message_index < 0 or current_message_index >= message_count:
            current_message_index = 0

        # 한 줄짜리 내비게이션. 이미지/문구 개수가 같으면 하나의 화살표로 동시에 이동합니다.
        # 다른 경우에는 문구 화살표를 추가하여 모든 카드 문구를 조회할 수 있게 합니다.
        if image_count > 1 or (message_count > 1 and message_count != image_count):
            control_left, control_right = st.columns([1, 1.35])
            image_changed = False
            with control_left:
                if image_count > 1:
                    prev_col, index_col, next_col = st.columns([1, 1.2, 1])
                    prev_clicked = prev_col.button(
                        "◀ 이전", key=f"{image_state_key}_prev", use_container_width=True,
                    )
                    next_clicked = next_col.button(
                        "다음 ▶", key=f"{image_state_key}_next", use_container_width=True,
                    )
                    if prev_clicked:
                        current_image_index = (current_image_index - 1) % image_count
                        image_changed = True
                    elif next_clicked:
                        current_image_index = (current_image_index + 1) % image_count
                        image_changed = True
                    st.session_state[image_state_key] = current_image_index
                    index_col.markdown(
                        f"<div style='text-align:center; padding-top:0.55rem; font-weight:700;'>"
                        f"{current_image_index + 1} / {image_count}</div>",
                        unsafe_allow_html=True,
                    )

            if image_changed and message_count:
                # 이미지 화살표 클릭 시 오른쪽 문구도 현재 이미지에 맞춰 전환합니다.
                current_message_index = daily_message_index_for_image(
                    daily_messages, current_image_index, image_count,
                )

            if message_count > 1 and message_count != image_count:
                with control_right:
                    msg_prev, msg_position, msg_next = st.columns([1, 1.2, 1])
                    if msg_prev.button("◀ 문구", key=f"{message_state_key}_prev", use_container_width=True):
                        current_message_index = (current_message_index - 1) % message_count
                    if msg_next.button("문구 ▶", key=f"{message_state_key}_next", use_container_width=True):
                        current_message_index = (current_message_index + 1) % message_count
                    msg_position.markdown(
                        f"<div style='text-align:center; padding-top:0.55rem; font-weight:700;'>"
                        f"{current_message_index + 1} / {message_count}</div>",
                        unsafe_allow_html=True,
                    )
            elif message_count:
                # 이미지와 문구 개수가 일치할 때는 언제나 동일한 순서를 유지합니다.
                current_message_index = current_image_index

        st.session_state[message_state_key] = current_message_index

        image_path = image_paths[current_image_index] if image_count else None
        if image_path is not None:
            try:
                modified_ns = image_path.stat().st_mtime_ns
            except OSError:
                modified_ns = 0
            mime, encoded = _encode_daily_image_cached(str(image_path), modified_ns)
            image_body = (
                f'<img src="data:{mime};base64,{encoded}" '
                f'alt="{html.escape(image_path.name)}">'
            )
        else:
            image_body = (
                '<div class="asset-empty">images 폴더에<br>'
                + html.escape(f"{asset_key}로 연결되는 이미지가 없습니다.")
                + '</div>'
            )

        # MMS 단독 / RCS 단독 / 병행 발송을 모두 지원하며 이미지 순서는 변경하지 않습니다.
        message_body = render_daily_send_message_html(
            daily_messages, current_image_index, image_count, current_message_index,
        )

        # 같은 HTML Grid 안에서 렌더링해 좌우 카드가 항상 동일한 세로 높이를 사용합니다.
        # 이미지는 object-fit: contain으로 원본 비율/내용을 변경하지 않습니다.
        asset_pair_html = f"""
        <div class="daily-asset-pair">
            <div class="asset-card asset-image-card">{image_body}</div>
            <div class="asset-card asset-message-card">{message_body}</div>
        </div>
        """
        st.markdown(asset_pair_html, unsafe_allow_html=True)

        key_token = hashlib.md5(
            f"{selected_date}|{time_value}|{material}".encode("utf-8")
        ).hexdigest()[:10]
        render_daily_material_response_analysis(
            selected_date=selected_date,
            time_value=time_value,
            material_age_raw=material_age_raw,
            material_region_raw=material_region_raw,
            key_prefix=f"daily_response_{key_token}",
            response_bundle=response_bundle,
        )

        # 발송 통계: 상세 표에서는 CTR을 함께 표시
        # 표시 순서: 구분(v1/v2) → 성별 → 연령 → SEG → 소재 → URL → 발송건수 → 클릭수 → CTR → CVR → 객단가 → SPM
        send_col = first_col(send_rows_df, ["발송 성공 건수", "총 발송 건수"])
        click_col = first_col(send_rows_df, ["클릭 수(uniq)", "클릭 수"])

        def _daily_stat_number(value) -> float:
            return float(
                pd.to_numeric(pd.Series([value]), errors="coerce").fillna(0).iloc[0]
            )

        send_view_rows = []
        for _, target_send_row in send_rows_df.iterrows():
            send_count = _daily_stat_number(target_send_row.get(send_col, 0)) if send_col else 0.0
            click_count = _daily_stat_number(target_send_row.get(click_col, 0)) if click_col else 0.0
            orders = _daily_stat_number(target_send_row.get("주문건수", 0))
            amount = _daily_stat_number(target_send_row.get("주문금액", 0))
            row_material = str(target_send_row.get("소재", "") or "").strip()
            if row_material.lower() in {"nan", "nat", "none", ""}:
                row_material = material
            send_view_rows.append({
                "구분": _daily_campaign_variant(target_send_row.get("캠페인명", "")),
                "성별": target_send_row.get("성별", ""),
                "연령": target_send_row.get("연령", ""),
                "SEG": target_send_row.get("SEG", ""),
                "소재": row_material,
                "URL": clean_identifier_value(target_send_row.get("URL", "")),
                "발송건수": fmt_num(send_count),
                "클릭수": fmt_num(click_count),
                "CTR": fmt_pct(click_count / send_count if send_count else 0),
                "CVR": fmt_pct(orders / click_count if click_count else 0),
                "객단가": fmt_num(amount / orders if orders else 0),
                "SPM": f"{(amount / send_count if send_count else 0):.1f}",
            })
        send_view = pd.DataFrame(send_view_rows)
        st.markdown('<div class="subsection-title">발송 통계</div>', unsafe_allow_html=True)
        _daily_send_view = clean_identifier_columns(send_view)
        selectable_dataframe(
            _daily_send_view,
            key=f"daily_send_stats_{selected_date}_{asset_slot}_{key_token}",
            use_container_width=True,
            hide_index=True,
            preserve_display_text=True,
        )

        if matched.empty:
            st.markdown('<div class="subsection-title">상품 실적</div>', unsafe_allow_html=True)
            st.info("해당 발송 건과 연결된 상품 실적이 없습니다.")
            st.markdown('<div class="subsection-title">상품 인사이트</div>', unsafe_allow_html=True)
            st.caption("연결된 상품 실적이 없어 상품 인사이트를 표시하지 않습니다.")
            continue

        display_cols = [
            "전시순서", "MD", "알파코드", "쇼라코드", "상품명",
            "정상가", "멤버십혜택가", "할인율", "추가노출",
            "주문건수", "주문수량", "주문금액",
            "재편성", "발송일 최저가", "최저가 확보",
            "최고매출", "최고일자", "최고타겟"
        ]
        product_view = matched[[c for c in display_cols if c in matched.columns]].copy()

        if "할인율" in product_view.columns:
            product_view["할인율"] = product_view["할인율"].map(format_discount_percent)
        for price_col in ["정상가", "멤버십혜택가", "주문금액", "최고매출", "발송일 최저가"]:
            if price_col in product_view.columns:
                product_view[price_col] = product_view[price_col].map(
                    lambda x: f"{format_integer_price(x)}원" if str(x).strip() not in ["", "nan", "None"] else ""
                )

        for count_col, unit in [("주문건수", "건"), ("주문수량", "개")]:
            if count_col in product_view.columns:
                product_view[count_col] = product_view[count_col].map(
                    lambda x, _unit=unit: f"{format_integer_price(x)}{_unit}" if str(x).strip() not in ["", "nan", "None"] else ""
                )

        if "최저가 확보" in product_view.columns:
            product_view = product_view.rename(columns={"최저가 확보": "최저가 여부"})

        # 합계행
        total_row = {c: "" for c in product_view.columns}
        first_display = product_view.columns[0]
        total_row[first_display] = "합계"
        if "주문건수" in product_view.columns:
            total_row["주문건수"] = f"{format_integer_price(matched['주문건수'].sum())}건"
        if "주문수량" in product_view.columns:
            total_row["주문수량"] = f"{format_integer_price(matched['주문수량'].sum())}개"
        if "주문금액" in product_view.columns:
            total_row["주문금액"] = f"{format_integer_price(matched['주문금액'].sum())}원"
        product_view = pd.concat([product_view, pd.DataFrame([total_row])], ignore_index=True)

        st.markdown('<div class="subsection-title">상품 실적</div>', unsafe_allow_html=True)
        _daily_product_view = clean_identifier_columns(product_view)
        selectable_dataframe(
            _daily_product_view,
            key=f"daily_product_stats_{selected_date}_{asset_slot}_{key_token}",
            use_container_width=True,
            hide_index=True,
            height=280,
            preserve_display_text=True,
        )

        st.markdown('<div class="subsection-title">상품 인사이트</div>', unsafe_allow_html=True)
        st.caption("상품별 영역은 기본 접힘 상태이며, 클릭하면 주요 인사이트와 최근 발송 이력을 확인할 수 있습니다.")

        for _daily_report_idx, report_item in enumerate(cached_reports):
            product_row = pd.Series(report_item["row"])
            saved_issue = report_item["issue"]
            report = report_item["report"]
            product_name = report["상품명"] or "상품명 없음"
            amount_text = compact_money(float(product_row.get("주문금액", 0) or 0))
            grade_text = report["상품등급"]
            target_text = target_label(product_row) or "타겟 정보 없음"

            with st.expander(
                f"{product_name} · {target_text} · {amount_text} · {grade_text}",
                expanded=False,
            ):
                issue_display = str((saved_issue or {}).get("표시문구", "")).strip()
                if issue_display:
                    st.markdown(f"**{issue_display}**")
                rows_html = []
                for item in report["인사이트"]:
                    evidence = f" <span class='evidence'>({item['evidence']})</span>" if item.get("evidence") else ""
                    rows_html.append(f"<div class='insight-row'>• {item['sentence']}{evidence}</div>")
                st.markdown("<div class='compact-insight'>" + "".join(rows_html) + "</div>", unsafe_allow_html=True)

                if report["위험요인"]:
                    st.caption("주의: " + " · ".join(report["위험요인"]))

                st.markdown("**최근 발송 이력**")
                if report["발송이력"].empty:
                    st.caption("동일 상품의 발송 이력이 없습니다.")
                else:
                    _daily_history_view = clean_identifier_columns(report["발송이력"])
                    selectable_dataframe(
                        _daily_history_view,
                        key=f"daily_product_history_{selected_date}_{asset_slot}_{key_token}_{_daily_report_idx}",
                        use_container_width=True,
                        hide_index=True,
                        height=min(210, 38 * (len(report["발송이력"]) + 1)),
                    )



# ─────────────────────────────────────────────────────────────────────────────
# 주간실적
# ─────────────────────────────────────────────────────────────────────────────
elif menu == "주간실적":
    st.markdown('<div class="section-title">📈 주간실적</div>', unsafe_allow_html=True)

    # 연도 → 주차 순서로 선택하여 같은 주차명이 연도별로 섞이지 않도록 함
    # 공유 URL 예: ?menu=weekly&year=2026&week=0713주차
    weekly_years = sorted(products["_year"].dropna().astype(int).unique(), reverse=True)

    _query_year_raw = _get_query_param("year")
    try:
        _query_year = int(_query_year_raw)
    except (TypeError, ValueError):
        _query_year = None

    _year_default_index = (
        weekly_years.index(_query_year)
        if _query_year in weekly_years
        else 0
    )
    selected_year = st.selectbox(
        "연도 선택",
        weekly_years,
        index=_year_default_index,
        key="weekly_selected_year",
    )

    year_products = products[products["_year"] == selected_year].copy()
    year_sends = sends[sends["_year"] == selected_year].copy()
    week_order = (
        year_products.groupby("주차")["_date"].min().sort_values()
        if not year_products.empty else pd.Series(dtype="datetime64[ns]")
    )
    weeks = [str(x) for x in week_order.index]
    if not weeks:
        st.info("선택한 연도의 주차 데이터가 없습니다.")
        st.stop()

    _query_week = _get_query_param("week").strip()
    _week_default_index = (
        weeks.index(_query_week)
        if _query_week in weeks
        else len(weeks) - 1
    )
    week = st.selectbox(
        "주차 선택",
        weeks,
        index=_week_default_index,
        key="weekly_selected_week",
    )

    # 현재 선택값을 주소창 URL에 즉시 반영.
    # 이 주소를 그대로 복사해 공유하면 동일 연도·주차로 바로 진입합니다.
    _set_weekly_deeplink(selected_year, week)
    st.caption("🔗 현재 브라우저 주소를 그대로 공유하면 이 주차 화면으로 바로 연결됩니다.")

    # 연도/주차 선택은 조회 기간의 기본값을 잡는 빠른 선택으로만 사용합니다.
    # 실제 기간은 전체 데이터 범위에서 자유롭게 지정하여 여러 주차를 합산 조회할 수 있습니다.
    _selected_week_products = year_products[year_products["주차"].astype(str) == week].copy()
    _week_start, _week_end = _weekly_period_bounds(
        int(selected_year), str(week), _selected_week_products
    )
    if pd.isna(_week_start) or pd.isna(_week_end):
        st.info("선택한 주차의 날짜 범위를 확인할 수 없습니다.")
        st.stop()

    _weekly_all_dates = pd.concat([
        pd.to_datetime(products.get("_date"), errors="coerce"),
        pd.to_datetime(sends.get("_date"), errors="coerce"),
    ], ignore_index=True).dropna().dt.normalize()
    _weekly_min_date = _weekly_all_dates.min()
    _weekly_max_date = _weekly_all_dates.max()

    # 선택 주차의 기본 범위가 실제 데이터 최대/최소일을 넘지 않도록 보정합니다.
    # (예: 진행 중인 현재 주차는 주차 종료일이 아직 데이터 최대일보다 뒤일 수 있음)
    _weekly_default_start = max(_week_start, _weekly_min_date)
    _weekly_default_end = min(_week_end, _weekly_max_date)
    if _weekly_default_start > _weekly_default_end:
        _weekly_default_start = _weekly_default_end = min(
            max(_week_start, _weekly_min_date), _weekly_max_date
        )
    _weekly_period_key = f"weekly_period_v2_{selected_year}_{week}"

    _weekly_period_value = st.date_input(
        "조회 기간",
        value=(_weekly_default_start.date(), _weekly_default_end.date()),
        min_value=_weekly_min_date.date(),
        max_value=_weekly_max_date.date(),
        format="YYYY-MM-DD",
        key=_weekly_period_key,
        help="전체 데이터 범위에서 시작일과 종료일을 자유롭게 지정합니다. 여러 주차를 선택하면 해당 기간 실적을 합산해 보여줍니다.",
    )
    if isinstance(_weekly_period_value, (tuple, list)):
        if len(_weekly_period_value) >= 2:
            _period_start = pd.Timestamp(_weekly_period_value[0]).normalize()
            _period_end = pd.Timestamp(_weekly_period_value[1]).normalize()
        elif len(_weekly_period_value) == 1:
            _period_start = _period_end = pd.Timestamp(_weekly_period_value[0]).normalize()
        else:
            _period_start, _period_end = _week_start, _week_end
    else:
        _period_start = _period_end = pd.Timestamp(_weekly_period_value).normalize()
    if _period_start > _period_end:
        _period_start, _period_end = _period_end, _period_start

    _weekly_period_token = f"{_period_start:%Y%m%d}_{_period_end:%Y%m%d}"
    _period_start_week = _period_start - pd.Timedelta(days=int(_period_start.dayofweek))
    _period_end_week = _period_end - pd.Timedelta(days=int(_period_end.dayofweek))
    _weekly_span_weeks = max(1, int((_period_end_week - _period_start_week).days // 7) + 1)
    _weekly_compare_offset = pd.Timedelta(days=7 * _weekly_span_weeks)
    _prev_period_start = (_period_start - _weekly_compare_offset).normalize()
    _prev_period_end = (_period_end - _weekly_compare_offset).normalize()
    _weekly_compare_label = "전주 대비" if _weekly_span_weeks == 1 else "이전 기간 대비"
    _weekly_compare_caption = "전주 비교" if _weekly_span_weeks == 1 else f"이전 {_weekly_span_weeks}주 비교"
    st.caption(
        f"조회 기간 {_period_start:%Y-%m-%d} ~ {_period_end:%Y-%m-%d} · "
        f"{_weekly_compare_caption} {_prev_period_start:%Y-%m-%d} ~ {_prev_period_end:%Y-%m-%d}"
    )

    _all_product_dates = pd.to_datetime(products["_date"], errors="coerce").dt.normalize()
    _all_send_dates = pd.to_datetime(sends["_date"], errors="coerce").dt.normalize()
    pw = products.loc[
        _all_product_dates.notna()
        & _all_product_dates.between(_period_start, _period_end, inclusive="both")
    ].copy()
    sw = sends.loc[
        _all_send_dates.notna()
        & _all_send_dates.between(_period_start, _period_end, inclusive="both")
    ].copy()

    # 주간실적 표 공통 운영구분 표시: 원본에 '재편성' 컬럼이 없더라도
    # 상품구분/신규구분/운영구분/편성구분 등 기존 운영구분 컬럼에서 안전하게 보완합니다.
    if "재편성" not in pw.columns:
        _weekly_operation_labels = _weekly_normalize_operation_labels(pw)
        pw["재편성"] = (
            _weekly_operation_labels
            if _weekly_operation_labels is not None
            else pd.Series("", index=pw.index, dtype="object")
        )

    if pw.empty or sw.empty:
        st.info("선택한 기간의 상품 또는 소재 데이터가 없습니다.")
        st.stop()

    send_col = first_col(sw, ["발송 성공 건수", "총 발송 건수"])
    click_col = first_col(sw, ["클릭 수(uniq)", "클릭 수"])
    send_count = sw[send_col].sum()
    click_count = sw[click_col].sum()
    order_count = sw["주문건수"].sum()
    amount = sw["주문금액"].sum()
    ctr = click_count / send_count if send_count else 0
    cvr = order_count / click_count if click_count else 0
    aov = amount / order_count if order_count else 0
    spm = amount / send_count if send_count else 0

    # 비교 기간은 선택 범위가 걸친 주 수만큼 이전으로 이동한 동일 요일 구간을 사용합니다.
    prev_pw = products.loc[
        _all_product_dates.notna()
        & _all_product_dates.between(_prev_period_start, _prev_period_end, inclusive="both")
    ].copy()
    prev_sw = sends.loc[
        _all_send_dates.notna()
        & _all_send_dates.between(_prev_period_start, _prev_period_end, inclusive="both")
    ].copy()
    prev_week = str(week)

    def prev_metric(column, default=0):
        return float(prev_sw[column].sum()) if not prev_sw.empty and column in prev_sw.columns else default

    prev_send = prev_metric(send_col)
    prev_click = prev_metric(click_col)
    prev_orders = prev_metric("주문건수")
    prev_amount = prev_metric("주문금액")
    prev_ctr = prev_click / prev_send if prev_send else 0
    prev_cvr = prev_orders / prev_click if prev_click else 0
    prev_aov = prev_amount / prev_orders if prev_orders else 0
    prev_spm = prev_amount / prev_send if prev_send else 0
    weekly_send_runs = _weekly_unique_send_count(sw)
    prev_weekly_send_runs = _weekly_unique_send_count(prev_sw)
    weekly_product_count = int(len(pw))
    prev_weekly_product_count = int(len(prev_pw))

    st.markdown('<div class="subsection-title">핵심 실적</div>', unsafe_allow_html=True)

    # CTR / CVR은 전체·MMS·RCS 각각 합산하고, 동일 채널의 이전 기간과 비교합니다.
    _weekly_channels_current = _weekly_channel_ctr_cvr_metrics(sw)
    _weekly_channels_previous = _weekly_channel_ctr_cvr_metrics(prev_sw)
    _weekly_core_hover_rows = _weekly_core_channel_hover_rows(sw, pw)

    cards = [
        ("발송횟수", f"{weekly_send_runs:,}회", weekly_delta(weekly_send_runs, prev_weekly_send_runs) if not prev_sw.empty else "-"),
        ("상품수", f"{weekly_product_count:,}건", weekly_delta(weekly_product_count, prev_weekly_product_count) if not prev_sw.empty else "-"),
        ("발송건수", f"{int(send_count):,}", weekly_delta(send_count, prev_send) if prev_sw is not None and not prev_sw.empty else "-"),
        ("주문건수", f"{int(order_count):,}건", weekly_delta(order_count, prev_orders) if not prev_sw.empty else "-"),
        ("주문금액", f"{int(amount):,}원", weekly_delta(amount, prev_amount) if not prev_sw.empty else "-"),
        ("CTR", f"{ctr*100:.1f}%", weekly_delta(ctr, prev_ctr, pp=True) if not prev_sw.empty else "-"),
        ("CVR", f"{cvr*100:.1f}%", weekly_delta(cvr, prev_cvr, pp=True) if not prev_sw.empty else "-"),
        ("객단가", f"{int(aov):,}원", weekly_delta(aov, prev_aov) if not prev_sw.empty else "-"),
        ("SPM", f"{spm:.1f}", weekly_delta(spm, prev_spm) if not prev_sw.empty else "-"),
    ]
    card_cols = st.columns(5)
    for i, (label, value, delta) in enumerate(cards):
        with card_cols[i % 5]:
            if label in {"CTR", "CVR"}:
                _channel_cells = []
                for _channel in ("전체", "MMS", "RCS"):
                    _current = _weekly_channels_current.get(_channel)
                    _previous = _weekly_channels_previous.get(_channel)
                    _channel_value = (
                        f'{_current[label] * 100:.1f}%' if _current is not None else '-'
                    )
                    _channel_delta = _weekly_kpi_delta_label(
                        _current, _previous, label, has_previous_data=not prev_sw.empty
                    )
                    _hover_html = _weekly_core_channel_hover_html(
                        _weekly_core_hover_rows.get(_channel, []), label, _channel
                    )
                    _channel_cells.append(
                        '<div class="weekly-channel-kpi-cell" tabindex="0">'
                        f'<div class="weekly-channel-kpi-name">{_channel}</div>'
                        f'<div class="weekly-channel-kpi-value">{_channel_value}</div>'
                        f'<div class="weekly-channel-kpi-delta {weekly_delta_class(_channel_delta)}">{_channel_delta}</div>'
                        f'<div class="weekly-channel-kpi-tooltip">{_hover_html}</div>'
                        '</div>'
                    )
                st.markdown(
                    '<div class="metric-card weekly-kpi-card weekly-core-kpi-card weekly-channel-kpi-card">'
                    f'<div class="metric-label">{label}</div>'
                    '<div class="weekly-channel-kpi-grid">'
                    + ''.join(_channel_cells) + '</div></div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f'<div class="metric-card weekly-kpi-card weekly-core-kpi-card"><div class="metric-label">{label}</div>'
                    '<div class="weekly-kpi-value-row">'
                    f'<div class="metric-value">{value}</div>'
                    f'<div class="metric-delta {weekly_delta_class(delta)}">{delta}</div>'
                    '</div></div>',
                    unsafe_allow_html=True,
                )
        if i == 4:
            card_cols = st.columns([1.55, 1.55, 0.8, 0.8])

    # 3번째 줄: 성별·연령 타겟별 CTR / SPM 4개 카드
    target_card_cols = st.columns(4)
    target_metrics = _weekly_target_ctr_spm_cards(sw, pw)
    prev_target_metrics = _weekly_target_ctr_spm_cards(prev_sw, prev_pw)
    for target_idx, (target_col, target_metric, prev_target_metric) in enumerate(zip(
        target_card_cols, target_metrics, prev_target_metrics
    )):
        target_ctr_display = (
            f'{float(target_metric["ctr"])*100:.1f}%'
            if target_metric["ctr"] is not None
            else "-"
        )
        target_spm_display = (
            f'{float(target_metric["spm"]):.1f}'
            if target_metric["spm"] is not None
            else "-"
        )
        target_ctr_delta = (
            weekly_delta(
                float(target_metric["ctr"]),
                float(prev_target_metric["ctr"]),
                pp=True,
            )
            if target_metric["ctr"] is not None
            and prev_target_metric["ctr"] is not None
            else "-"
        )
        target_spm_delta = (
            weekly_delta(
                float(target_metric["spm"]),
                float(prev_target_metric["spm"]),
            )
            if target_metric["spm"] is not None
            and prev_target_metric["spm"] is not None
            else "-"
        )
        with target_col:
            _ctr_hover_rows = target_metric.get("ctr_hover", [])
            if isinstance(_ctr_hover_rows, list) and _ctr_hover_rows:
                _ctr_hover_html = (
                    '<div class="weekly-target-tooltip-title">소재별 CTR</div>'
                    '<div class="weekly-target-tooltip-table">'
                    '<div class="weekly-target-tooltip-cell weekly-target-tooltip-head">소재</div>'
                    '<div class="weekly-target-tooltip-cell weekly-target-tooltip-head">발송일</div>'
                    '<div class="weekly-target-tooltip-cell weekly-target-tooltip-head">시간대</div>'
                    '<div class="weekly-target-tooltip-cell weekly-target-tooltip-head">CTR</div>'
                    + "".join(
                        '<div class="weekly-target-tooltip-cell">' + _html.escape(str(row.get("material", "-"))) + '</div>'
                        '<div class="weekly-target-tooltip-cell">' + _html.escape(str(row.get("date", "-"))) + '</div>'
                        '<div class="weekly-target-tooltip-cell">' + _html.escape(str(row.get("time", "-"))) + '</div>'
                        '<div class="weekly-target-tooltip-cell">' + _html.escape(str(row.get("ctr", "-"))) + '</div>'
                        for row in _ctr_hover_rows
                    )
                    + '</div>'
                )
            else:
                _ctr_hover_html = (
                    '<div class="weekly-target-tooltip-title">소재별 CTR</div>'
                    '<div class="weekly-target-tooltip-line">데이터 없음</div>'
                )
            _spm_hover_lines = [
                _html.escape(line)
                for line in str(target_metric.get("spm_hover", "")).splitlines()
                if str(line).strip()
            ]
            _spm_hover_html = "".join(
                (f'<div class="weekly-target-tooltip-title">{line}</div>' if idx == 0
                 else f'<div class="weekly-target-tooltip-line">{line}</div>')
                for idx, line in enumerate(_spm_hover_lines)
            )
            _target_position_class = " weekly-target-card-pos-right" if target_idx >= 2 else ""
            st.markdown(
                f'<div class="metric-card weekly-target-card{_target_position_class}">'
                f'<div class="metric-label">{target_metric["label"]}</div>'
                '<div class="weekly-target-metrics">'
                '<div class="weekly-target-metric">'
                '<div class="weekly-target-metric-name">CTR</div>'
                '<div class="weekly-target-metric-value-row">'
                f'<div class="weekly-target-metric-value">{target_ctr_display}</div>'
                f'<div class="weekly-target-metric-delta {weekly_delta_class(target_ctr_delta)}">{target_ctr_delta}</div>'
                '</div>'
                f'<div class="weekly-target-tooltip">{_ctr_hover_html}</div>'
                '</div>'
                '<div class="weekly-target-metric">'
                '<div class="weekly-target-metric-name">SPM</div>'
                '<div class="weekly-target-metric-value-row">'
                f'<div class="weekly-target-metric-value">{target_spm_display}</div>'
                f'<div class="weekly-target-metric-delta {weekly_delta_class(target_spm_delta)}">{target_spm_delta}</div>'
                '</div>'
                f'<div class="weekly-target-tooltip">{_spm_hover_html}</div>'
                '</div></div></div>',
                unsafe_allow_html=True,
            )

    # 4번째 줄: MMS 실적 비중 / 상품 편성 구성
    _mms_stats = _weekly_mms_share_stats_range(
        sw, overall_performance, _period_start, _period_end
    )
    _prev_mms_stats = (
        _weekly_mms_share_stats_range(
            prev_sw, overall_performance, _prev_period_start, _prev_period_end
        )
        if not prev_sw.empty
        else None
    )
    _mms_delta = (
        weekly_delta(
            float(_mms_stats["amount_share"]),
            float(_prev_mms_stats["amount_share"]),
            pp=True,
        )
        if _mms_stats.get("available")
        and _prev_mms_stats is not None
        and _prev_mms_stats.get("available")
        else "-"
    )
    _mms_share_display = (
        f'{float(_mms_stats["amount_share"])*100:.1f}%'
        if _mms_stats.get("available")
        else "-"
    )
    _mms_share_pct = (
        float(_mms_stats["amount_share"]) * 100
        if _mms_stats.get("available")
        else 0.0
    )
    _mms_donut_radius = 52
    _mms_donut_circumference = 2 * math.pi * _mms_donut_radius
    _mms_donut_progress = min(max(_mms_share_pct, 0.0), 100.0)
    _mms_donut_offset = _mms_donut_circumference * (1 - _mms_donut_progress / 100.0)
    _mms_amount_display = f'{int(float(_mms_stats.get("amount", 0))):,}원'
    _overall_amount_display = (
        f'{int(float(_mms_stats.get("total_amount", 0))):,}원'
        if _mms_stats.get("available")
        else "-"
    )

    # 선택 기간 내 월~금 각각의 MMS 주문금액 / 전체 주문금액 비중.
    # 여러 주를 묶어 조회한 경우에도 같은 요일끼리 합산해 계산합니다.
    _weekday_share_items = []
    _weekday_defs = [(0, "월"), (1, "화"), (2, "수"), (3, "목"), (4, "금")]
    _sw_dates = pd.to_datetime(sw.get("_date"), errors="coerce").dt.normalize() if not sw.empty and "_date" in sw.columns else pd.Series(pd.NaT, index=sw.index)
    _overall_dates = (
        pd.to_datetime(overall_performance.get("_date"), errors="coerce").dt.normalize()
        if overall_performance is not None and not overall_performance.empty and "_date" in overall_performance.columns
        else pd.Series(dtype="datetime64[ns]")
    )
    for _weekday_num, _weekday_name in _weekday_defs:
        _mms_weekday_amount = 0.0
        _overall_weekday_amount = 0.0

        if not sw.empty and "주문금액" in sw.columns and not _sw_dates.empty:
            _mms_weekday_mask = (
                _sw_dates.notna()
                & _sw_dates.between(pd.Timestamp(_period_start).normalize(), pd.Timestamp(_period_end).normalize(), inclusive="both")
                & _sw_dates.dt.weekday.eq(_weekday_num)
            )
            _mms_weekday_amount = float(
                pd.to_numeric(sw.loc[_mms_weekday_mask, "주문금액"], errors="coerce").fillna(0).sum()
            )

        if not _overall_dates.empty and "주문금액" in overall_performance.columns:
            _overall_weekday_mask = (
                _overall_dates.notna()
                & _overall_dates.between(pd.Timestamp(_period_start).normalize(), pd.Timestamp(_period_end).normalize(), inclusive="both")
                & _overall_dates.dt.weekday.eq(_weekday_num)
            )
            _overall_weekday_amount = float(
                pd.to_numeric(
                    overall_performance.loc[_overall_weekday_mask, "주문금액"],
                    errors="coerce",
                ).fillna(0).sum()
            )

        _weekday_share = (
            _mms_weekday_amount / _overall_weekday_amount
            if _overall_weekday_amount > 0
            else None
        )
        _weekday_share_items.append(
            (_weekday_name, f"{_weekday_share * 100:.1f}%" if _weekday_share is not None else "-")
        )

    _weekday_share_html = "".join(
        f'<div class="weekly-mms-weekday-item">'
        f'<div class="weekly-mms-weekday-name">{_weekday_name}</div>'
        f'<div class="weekly-mms-weekday-value">{_weekday_value}</div>'
        f'</div>'
        for _weekday_name, _weekday_value in _weekday_share_items
    )

    _mix = _weekly_operation_mix(pw)
    _prev_mix = _weekly_operation_mix(prev_pw) if not prev_pw.empty else None

    def _mix_delta(name: str) -> str:
        if _prev_mix is None or _prev_mix.get("total", 0) <= 0:
            return "-"
        return weekly_delta(
            _mix[name]["share"],
            _prev_mix[name]["share"],
            pp=True,
        )

    _mix_unclassified = int(_mix.get("미분류", 0))
    _mix_note = (
        f'<div class="weekly-breakdown-sub">총 편성건수 {_mix["total"]:,}건 / 미분류 {_mix_unclassified:,}건</div>'
        if _mix_unclassified > 0
        else f'<div class="weekly-breakdown-sub">총 편성건수 {_mix["total"]:,}건 기준</div>'
    )

    breakdown_left, breakdown_right = st.columns(2)
    with breakdown_left:
        st.markdown(
            f'''
            <div class="metric-card weekly-breakdown-card weekly-breakdown-equal weekly-mms-share-card">
                <div class="metric-label">MMS 실적 비중</div>
                <div class="weekly-mms-share-layout">
                    <div class="weekly-mms-donut-wrap">
                        <div class="weekly-mms-donut">
                            <svg viewBox="0 0 140 140" aria-hidden="true">
                                <circle cx="70" cy="70" r="{_mms_donut_radius}" fill="none" stroke="#e5e7eb" stroke-width="14"></circle>
                                <circle cx="70" cy="70" r="{_mms_donut_radius}" fill="none" stroke="#2f6fec" stroke-width="14" stroke-linecap="round"
                                    stroke-dasharray="{_mms_donut_circumference:.2f}"
                                    stroke-dashoffset="{_mms_donut_offset:.2f}"></circle>
                            </svg>
                            <div class="weekly-mms-donut-center">
                                <div class="weekly-mms-donut-value">{_mms_share_display}</div>
                                <div class="weekly-mms-donut-label">MMS 실적 비중</div>
                            </div>
                        </div>
                    </div>
                    <div class="weekly-mms-info">
                        <div class="weekly-mms-amounts-row">
                            <div>
                                <div class="weekly-mms-amount-label">MMS 주문금액</div>
                                <div class="weekly-mms-amount-value">{_mms_amount_display}</div>
                            </div>
                            <div>
                                <div class="weekly-mms-amount-label">전체 주문금액</div>
                                <div class="weekly-mms-amount-value">{_overall_amount_display}</div>
                            </div>
                        </div>
                        <div class="metric-delta {weekly_delta_class(_mms_delta)}">{_mms_delta}</div>
                        <div class="weekly-mms-weekday-wrap">
                            <div class="weekly-mms-weekday-label">월~금 MMS 실적 비중</div>
                            <div class="weekly-mms-weekday-grid">{_weekday_share_html}</div>
                        </div>
                    </div>
                </div>
            </div>
            ''',
            unsafe_allow_html=True,
        )

    with breakdown_right:
        _rerun_delta = _mix_delta("재편성")
        _similar_delta = _mix_delta("유사신규")
        _new_delta = _mix_delta("신규")
        st.markdown(
            f'''
            <div class="metric-card weekly-breakdown-card weekly-breakdown-equal">
                <div class="metric-label">상품 편성 구성 <span style="font-weight:500; color:var(--muted);">(편성건수 기준)</span></div>
                <div class="weekly-mix-grid">
                    <div class="weekly-mix-item">
                        <div class="weekly-mix-name">재편성</div>
                        <div class="weekly-mix-value">{_mix["재편성"]["share"]*100:.1f}%</div>
                        <div class="weekly-mix-meta">{_mix["재편성"]["count"]:,}건</div>
                        <div class="weekly-mix-meta {weekly_delta_class(_rerun_delta)}">{_rerun_delta}</div>
                    </div>
                    <div class="weekly-mix-item">
                        <div class="weekly-mix-name">유사신규 / 신규(타겟)</div>
                        <div class="weekly-mix-value">{_mix["유사신규"]["share"]*100:.1f}%</div>
                        <div class="weekly-mix-meta">{_mix["유사신규"]["count"]:,}건</div>
                        <div class="weekly-mix-meta {weekly_delta_class(_similar_delta)}">{_similar_delta}</div>
                    </div>
                    <div class="weekly-mix-item">
                        <div class="weekly-mix-name">신규</div>
                        <div class="weekly-mix-value">{_mix["신규"]["share"]*100:.1f}%</div>
                        <div class="weekly-mix-meta">{_mix["신규"]["count"]:,}건</div>
                        <div class="weekly-mix-meta {weekly_delta_class(_new_delta)}">{_new_delta}</div>
                    </div>
                </div>
                {_mix_note}
            </div>
            ''',
            unsafe_allow_html=True,
        )

    st.markdown(
        '<div class="subsection-title">실적 추이 · 발송 현황</div>',
        unsafe_allow_html=True,
    )
    weekly_core = _menu_cache_get(
        "weekly_core_bundle_v12_dashboard_colors",
        (int(selected_year), str(week), _weekly_period_token),
        lambda: _build_weekly_core_bundle(
            int(selected_year), str(week), pw, sw
        ),
        max_entries=10,
    )

    chart_left, chart_right = st.columns(2)
    with chart_left:
        st.plotly_chart(
            _weekly_black_plotly_text(weekly_core["product_chart"]),
            use_container_width=True,
            config={"displayModeBar": False},
        )
    with chart_right:
        st.plotly_chart(
            _weekly_black_plotly_text(weekly_core["send_chart"]),
            use_container_width=True,
            config={"displayModeBar": False},
        )

    # 발송 단위로 이미지·MMS 문구·상품 실적을 한 화면에서 함께 넘겨봅니다.
    # 상품 시트의 주차 라벨이 아니라 실제 발송일·시간대로 다시 연결하므로
    # 해당 연도의 전체 상품행을 넘기고 캐러셀 내부에서 정확히 필터링합니다.
    render_weekly_send_carousel(
        pw, sw, messages, int(selected_year), f"{week}_{_weekly_period_token}"
    )

    # 선택 주차 소재 반응 로우를 전체 합산해 성·연령 / 지역 분포를 한 줄로 표시
    render_weekly_material_response_analysis(
        _period_start,
        _period_end,
        material_age_raw,
        material_region_raw,
        key_prefix=f"weekly_response_{selected_year}_{week}_{_weekly_period_token}",
    )

    # 대·중·소카테고리 편성 및 주문 비중
    cat_left, cat_mid, cat_right = st.columns(3)

    with cat_left:
        big_table = weekly_core["big_table"].copy()
        if big_table.empty:
            st.info("대카테고리 데이터가 없습니다.")
        else:
            st.plotly_chart(
                category_pie_chart(
                    big_table,
                    "대카테고리 주문비중",
                    pw=pw,
                    category_col=first_col(pw, ["대카", "대카테고리", "대분류"]),
                ),
                use_container_width=True,
                config={"displayModeBar": False},
            )
            _weekly_table_title("대카테고리 편성 및 주문 비중")
            _big_table_display = clean_identifier_columns(weekly_display_format(big_table))
            selectable_dataframe(
                _style_weekly_category_total(_big_table_display),
                summary_df=_big_table_display,
                key=f"weekly_big_category_{selected_year}_{week}",
                use_container_width=True,
                hide_index=True,
                height=430,
            )

    with cat_mid:
        mid_table = weekly_core["mid_table"].copy()
        if mid_table.empty:
            st.info("중카테고리 데이터가 없습니다.")
        else:
            st.plotly_chart(
                category_pie_chart(
                    mid_table,
                    "중카테고리 주문비중",
                    pw=pw,
                    category_col=first_col(pw, ["중카", "중카테고리", "중분류"]),
                ),
                use_container_width=True,
                config={"displayModeBar": False},
            )
            _weekly_table_title("중카테고리 편성 및 주문 비중")
            _mid_table_display = clean_identifier_columns(weekly_display_format(mid_table))
            selectable_dataframe(
                _style_weekly_category_total(_mid_table_display),
                summary_df=_mid_table_display,
                key=f"weekly_mid_category_{selected_year}_{week}",
                use_container_width=True,
                hide_index=True,
                height=560,
            )

    with cat_right:
        small_table = weekly_core["small_table"].copy()
        if small_table.empty:
            st.info("소카테고리 데이터가 없습니다.")
        else:
            st.plotly_chart(
                category_pie_chart(
                    small_table,
                    "소카테고리 주문비중",
                    pw=pw,
                    category_col=first_col(pw, ["소카", "소카테고리", "소분류", "세부카테고리"]),
                ),
                use_container_width=True,
                config={"displayModeBar": False},
            )
            _weekly_table_title("소카테고리 편성 및 주문 비중")
            _small_table_display = clean_identifier_columns(weekly_display_format(small_table))
            selectable_dataframe(
                _style_weekly_category_total(_small_table_display),
                summary_df=_small_table_display,
                key=f"weekly_small_category_{selected_year}_{week}",
                use_container_width=True,
                hide_index=True,
                height=560,
            )

    st.markdown('<div class="subsection-title">상세 데이터</div>', unsafe_allow_html=True)
    (
        product_tab,
        material_tab,
        seg_tab,
        weekday_tab,
        time_tab,
        rank_tab,
        analysis_tab,
    ) = st.tabs([
        "상품 실적", "소재 실적", "SEG 실적", "요일 실적",
        "시간대 실적", "MMS 상품", "분석 · 추천 · 소싱",
    ])

    with analysis_tab:
        load_weekly_analysis = st.toggle(
            "상세 분석 · 추천 · 소싱 불러오기",
            value=False,
            key=f"weekly_analysis_load_{selected_year}_{week}_{_weekly_period_token}",
            help="핵심 실적과 상세표를 먼저 표시하고, 분석이 필요할 때만 계산해 메뉴 이동 속도를 높입니다.",
        )
        if not load_weekly_analysis:
            st.info("버튼을 켜면 주간 인사이트, 재편성 추천, 신규·유사신규 소싱 제안을 불러옵니다.")
        else:
            weekly_analysis = _menu_cache_get(
                "weekly_analysis_bundle_v3_period",
                (int(selected_year), str(week), _weekly_period_token),
                lambda: _build_weekly_analysis_bundle(
                    products, sends, int(selected_year), str(week), pw, sw
                ),
                max_entries=10,
            )
            report = weekly_analysis["report"]
            if weekly_analysis.get("fallback_used"):
                st.warning("주간 인사이트 일부 데이터 조건을 확인하지 못해 기본 실적 기준으로 표시했습니다.")
            # 4개 의사결정 섹션: 제목은 굵게, 내용은 불필요한 빈 줄 없이 한 줄씩 표시
            report_lines = [line.strip() for line in report.splitlines() if line.strip()]
            report_html = []
            for line in report_lines:
                if line.startswith("■ "):
                    report_html.append(
                        f'<div style="font-weight:700; margin-top:14px; margin-bottom:4px;">{line}</div>'
                    )
                else:
                    report_html.append(
                        f'<div style="margin:0 0 3px 0; line-height:1.55;">{line}</div>'
                    )
            st.markdown(
                '<div class="insight-box">' + "".join(report_html) + '</div>',
                unsafe_allow_html=True,
            )

            st.markdown("### 상세 데이터 보기")

            # MD 의사결정용 상세
            try:
                _md_rec_df = weekly_analysis["md_rec_df"]
                _md_src_df = weekly_analysis["md_src_df"]

                with st.expander("▶ 금주 재편성 추천 상품", expanded=False):
                    if _md_rec_df.empty:
                        st.caption("근거 기준을 충족한 재편성 추천 상품이 없습니다.")
                    else:
                        selectable_dataframe(
                            _md_rec_df,
                            key=f"weekly_md_rec_{selected_year}_{week}",
                            use_container_width=True, hide_index=True,
                        )

                with st.expander("▶ 신규·유사신규 소싱 제안", expanded=False):
                    if _md_src_df.empty:
                        st.caption("전년 동일 주차의 실제 발송 상품 중 주문금액 300만원 이상 상품이 없습니다.")
                    else:
                        st.caption("전년 동일 주차의 실제 발송 상품 중 주문금액 300만원 이상 고성과 상품 기준")
                        selectable_dataframe(
                            _md_src_df,
                            key=f"weekly_md_src_{selected_year}_{week}",
                            use_container_width=True, hide_index=True,
                        )
            except Exception as _md_exc:
                st.caption(f"MD 상세 분석을 불러오지 못했습니다: {type(_md_exc).__name__}")
            detail_sections = [
                "MMS 상품 실적",
                "상품별 상세 인사이트",
                "최저가 미확보 상품",
            ]
            detail_report = weekly_analysis["detail_report"]
            if weekly_analysis.get("detail_error") and not detail_report:
                detail_report = ""
            # 상세 데이터 보기에서도 화면용 상품명 축약을 동일 적용
            detail_product_names = sorted(
                pw["상품명"].dropna().astype(str).unique().tolist(),
                key=len,
                reverse=True,
            )
            for original_name in detail_product_names:
                short_name = _short_weekly_product_name(original_name)
                if short_name and short_name != original_name:
                    detail_report = detail_report.replace(original_name, short_name)
            # 기존 상세 분석의 각 섹션을 개별 한 줄 expander로 분리
            detail_map = {}
            current_title = None
            current_lines = []
            title_map = {
                "■ MMS 상품 실적": "MMS 상품 실적",
                "■ MMS 발송 통계": "MMS 발송 통계",
                "■ 카테고리 분석": "카테고리 분석",
                "■ SEG 분석": "SEG 분석",
                "■ 요일·시간대 분석": "요일·시간대 분석",
                "■ 상품 인사이트": "상품별 상세 인사이트",
                "■ 최저가 미확보 상품": "최저가 미확보 상품",
            }
            for raw_line in detail_report.splitlines():
                line = raw_line.strip()
                if line in title_map:
                    if current_title is not None:
                        detail_map[current_title] = "\n".join(current_lines).strip()
                    current_title = title_map[line]
                    current_lines = []
                elif current_title is not None and line:
                    current_lines.append(line)
            if current_title is not None:
                detail_map[current_title] = "\n".join(current_lines).strip()

            for section_name in detail_sections:
                with st.expander(f"▶ {section_name}", expanded=False):
                    section_text = detail_map.get(section_name, "해당 기간 데이터가 없습니다.")
                    if section_name == "상품별 상세 인사이트":
                        section_html = _weekly_product_insight_section_html(section_text)
                    else:
                        section_lines = [x.strip() for x in section_text.splitlines() if x.strip()]
                        section_html = "".join(
                            f'<div style="margin:0 0 3px 0; line-height:1.55;">'
                            f'{_html.escape(x)}</div>'
                            for x in section_lines
                        )
                    st.markdown(
                        f'<div class="insight-box">{section_html}</div>',
                        unsafe_allow_html=True,
                    )

    with product_tab:
        total_amount = pw["주문금액"].sum()
        pw["주문비중"] = pw["주문금액"] / total_amount if total_amount else 0

        # 동일 발송 조건(일자/요일/시간대/성별/연령/소재)의 상품을 연속 배치합니다.
        # 그룹 내부에서는 전시순서 → 상품명 순으로 정렬합니다.
        group_sort_cols = [
            "_date", "요일", "시간대", "성별", "연령", "소재",
            "전시순서", "상품명",
        ]
        sort_cols = [c for c in group_sort_cols if c in pw.columns]
        product_sorted = pw.sort_values(sort_cols, kind="stable") if sort_cols else pw
        cols = [
            "일자", "요일", "시간대", "성별", "연령", "소재", "MD",
            "전시순서", "상품명", "멤버십혜택가",
            "주문건수", "주문수량", "주문금액",
            "추가노출", "재편성", "주문비중"
        ]
        view = product_sorted[[c for c in cols if c in product_sorted.columns]].copy()

        # 같은 일자/요일/시간대/성별/연령/소재는 하나의 발송 그룹으로 보고,
        # 각 그룹의 마지막 상품 행 아래에 굵은 구분선을 표시합니다.
        group_cols = [c for c in ["일자", "요일", "시간대", "성별", "연령", "소재"] if c in view.columns]
        group_end_rows: set[int] = set()
        if group_cols and not view.empty:
            group_keys = (
                view[group_cols]
                .fillna("")
                .astype(str)
                .apply(lambda row: tuple(v.strip() for v in row), axis=1)
                .tolist()
            )
            for idx in range(len(group_keys)):
                if idx == len(group_keys) - 1 or group_keys[idx] != group_keys[idx + 1]:
                    group_end_rows.add(idx)

        total = {c: "" for c in view.columns}
        total[view.columns[0]] = "총합계"
        for c in ["주문건수", "주문수량", "주문금액"]:
            if c in view.columns:
                total[c] = product_sorted[c].sum()
        if "주문비중" in view.columns:
            total["주문비중"] = 1.0
        view = pd.concat([view, pd.DataFrame([total])], ignore_index=True)
        formatted_view = clean_identifier_columns(weekly_display_format(view))
        render_weekly_product_grouped_table(
            view,
            formatted_view,
            group_end_rows,
            height=680,
        )

    with material_tab:
        material = pd.DataFrame({
            "연도": selected_year,
            "주차": sw["주차"],
            "일자": sw.get("일자", sw["_date"].dt.strftime("%m%d")),
            "요일": sw.get("요일", ""),
            "시간대": sw.get("시간대", ""),
            "소재": sw.get("소재", ""),
            "성별": sw.get("성별", ""),
            "연령": sw.get("연령", ""),
            "상품수": sw.get("상품수", 0),
            "발송성공건수": sw[send_col],
            "클릭수(uniq)": sw[click_col],
            "CTR(uniq)": safe_div(sw[click_col], sw[send_col]),
            "CVR(클릭>구매)": safe_div(sw["주문건수"], sw[click_col]),
            "객단가": safe_div(sw["주문금액"], sw["주문건수"]),
            "SPM": safe_div(sw["주문금액"], sw[send_col]),
            "주문건수": sw["주문건수"],
            "주문수량": sw["주문수량"],
            "주문금액": sw["주문금액"],
        }).fillna(0)
        _weekly_material_view = clean_identifier_columns(weekly_display_format(material))
        selectable_dataframe(
            _weekly_material_view,
            key=f"weekly_material_{selected_year}_{week}",
            use_container_width=True, hide_index=True, height=570
        )

    with seg_tab:
        seg = weekly_core["seg_table"].copy()
        seg.insert(0, "주차", week)
        seg.insert(0, "연도", selected_year)
        cols = ["연도", "주차", "성별", "연령", "발송횟수", "CTR(uniq)", "CVR(클릭>구매)", "객단가", "SPM", "주문금액", "발송당매출(발송횟수)"]
        _weekly_seg_view = clean_identifier_columns(weekly_display_format(seg[cols]))
        selectable_dataframe(
            _weekly_seg_view,
            key=f"weekly_seg_{selected_year}_{week}",
            use_container_width=True, hide_index=True
        )

    with weekday_tab:
        weekday = weekly_core["weekday_table"].copy()
        weekday.insert(0, "주차", week)
        weekday.insert(0, "연도", selected_year)
        cols = ["연도", "주차", "요일", "발송횟수", "CTR(uniq)", "CVR(클릭>구매)", "객단가", "SPM", "주문금액", "발송당매출(발송횟수)"]
        _weekly_weekday_view = clean_identifier_columns(weekly_display_format(weekday[cols]))
        selectable_dataframe(
            _weekly_weekday_view,
            key=f"weekly_weekday_{selected_year}_{week}",
            use_container_width=True, hide_index=True
        )

    with time_tab:
        time_df = weekly_core["time_table"].copy()
        time_df.insert(0, "주차", week)
        time_df.insert(0, "연도", selected_year)
        cols = ["연도", "주차", "시간대", "발송횟수", "CTR(uniq)", "CVR(클릭>구매)", "객단가", "SPM", "주문금액", "발송당매출(발송횟수)"]
        _weekly_time_view = clean_identifier_columns(weekly_display_format(time_df[cols]))
        selectable_dataframe(
            _weekly_time_view,
            key=f"weekly_time_{selected_year}_{week}",
            use_container_width=True, hide_index=True
        )

    with rank_tab:
        rank = weekly_core["rank_table"].copy()
        rank.insert(0, "주차", week)
        rank.insert(0, "연도", selected_year)
        rank_cols = [
            "연도", "주차", "알파코드", "쇼라코드", "상품명",
            "재편성", "발송횟수", "주문건수", "주문수량", "주문금액"
        ]
        rank = rank[[c for c in rank_cols if c in rank.columns]].copy()
        _weekly_rank_view = clean_identifier_columns(weekly_display_format(rank))
        selectable_dataframe(
            _weekly_rank_view,
            key=f"weekly_rank_{selected_year}_{week}",
            use_container_width=True, hide_index=True, height=680
        )



# ─────────────────────────────────────────────────────────────────────────────
# 월간실적
# ─────────────────────────────────────────────────────────────────────────────
elif menu == "월간실적":
    monthly_v2 = True  # kt_app.py 최신 V2 화면을 기본 월간실적으로 사용
    _monthly_title = "📊 쇼핑라운지 실적 리포트"
    st.markdown(f'<div class="section-title">{_monthly_title}</div>', unsafe_allow_html=True)

    _monthly_dates = pd.concat([
        pd.to_datetime(products.get("_date"), errors="coerce"),
        pd.to_datetime(sends.get("_date"), errors="coerce"),
    ], ignore_index=True).dropna()
    if _monthly_dates.empty:
        st.info("월간실적을 표시할 발송일 데이터가 없습니다.")
        st.stop()

    _monthly_years = sorted(_monthly_dates.dt.year.astype(int).unique().tolist(), reverse=True)
    try:
        _monthly_query_year = int(_get_query_param("year"))
    except (TypeError, ValueError):
        _monthly_query_year = None
    try:
        _monthly_query_month = int(_get_query_param("month"))
    except (TypeError, ValueError):
        _monthly_query_month = None
    _monthly_send_type_options = ["전체", "MMS", "RCS"]
    _monthly_query_send_type = str(_get_query_param("send_type") or "전체").strip().upper()
    if _monthly_query_send_type not in _monthly_send_type_options:
        _monthly_query_send_type = "전체"

    _month_filter_left, _month_filter_right, _month_filter_type, _month_filter_note = st.columns([1, 1, 1, 3])
    with _month_filter_left:
        monthly_year = st.selectbox(
            "연도 선택",
            _monthly_years,
            index=_monthly_years.index(_monthly_query_year) if _monthly_query_year in _monthly_years else 0,
            key="monthly_selected_year",
        )
    _available_months = sorted(
        _monthly_dates.loc[_monthly_dates.dt.year.eq(int(monthly_year))].dt.month.astype(int).unique().tolist(),
        reverse=True,
    )
    with _month_filter_right:
        monthly_month = st.selectbox(
            "월 선택",
            _available_months,
            index=_available_months.index(_monthly_query_month) if _monthly_query_month in _available_months else 0,
            format_func=lambda value: f"{int(value):02d}월",
            key="monthly_selected_month",
        )
    with _month_filter_type:
        monthly_send_type = st.selectbox(
            "발송 유형",
            _monthly_send_type_options,
            index=_monthly_send_type_options.index(_monthly_query_send_type),
            key="monthly_selected_send_type",
        )
    with _month_filter_note:
        st.markdown(
            '<div style="padding-top:2rem;color:#6b7280;font-size:13px;">'
            '연도·월은 기간 기본값 선택용 · 실제 조회 기간은 여러 달을 자유롭게 합산 가능'
            '</div>',
            unsafe_allow_html=True,
        )

    _month_start = pd.Timestamp(year=int(monthly_year), month=int(monthly_month), day=1).normalize()
    _month_end = (_month_start + pd.offsets.MonthEnd(0)).normalize()
    _monthly_min_date = _monthly_dates.min().normalize()
    _monthly_max_date = _monthly_dates.max().normalize()
    # 선택 월의 기본 범위가 실제 데이터 최대/최소일을 넘지 않도록 보정합니다.
    # 진행 중인 현재 월은 월말(예: 10/31)이 실제 데이터 마지막 날(예: 10/22)보다 뒤일 수 있습니다.
    _monthly_default_start = max(_month_start, _monthly_min_date)
    _monthly_default_end = min(_month_end, _monthly_max_date)
    if _monthly_default_start > _monthly_default_end:
        _monthly_default_start = _monthly_default_end = min(
            max(_month_start, _monthly_min_date), _monthly_max_date
        )
    _monthly_period_key = (
        f"monthly_period_v2_{'v2' if monthly_v2 else 'v1'}_"
        f"{monthly_year}_{monthly_month}"
    )

    _monthly_period_value = st.date_input(
        "조회 기간",
        value=(_monthly_default_start.date(), _monthly_default_end.date()),
        min_value=_monthly_min_date.date(),
        max_value=_monthly_max_date.date(),
        format="YYYY-MM-DD",
        key=_monthly_period_key,
        help="전체 데이터 범위에서 시작일과 종료일을 자유롭게 지정합니다. 여러 달을 선택하면 해당 기간 실적을 합산해 보여줍니다.",
    )
    if isinstance(_monthly_period_value, (tuple, list)):
        if len(_monthly_period_value) >= 2:
            _monthly_period_start = pd.Timestamp(_monthly_period_value[0]).normalize()
            _monthly_period_end = pd.Timestamp(_monthly_period_value[1]).normalize()
        elif len(_monthly_period_value) == 1:
            _monthly_period_start = _monthly_period_end = pd.Timestamp(_monthly_period_value[0]).normalize()
        else:
            _monthly_period_start, _monthly_period_end = _month_start, _month_end
    else:
        _monthly_period_start = _monthly_period_end = pd.Timestamp(_monthly_period_value).normalize()
    if _monthly_period_start > _monthly_period_end:
        _monthly_period_start, _monthly_period_end = _monthly_period_end, _monthly_period_start

    _monthly_prev_start, _monthly_prev_end = _monthly_previous_aligned_range(
        _monthly_period_start, _monthly_period_end
    )
    _monthly_span_months = max(
        1,
        (_monthly_period_end.year - _monthly_period_start.year) * 12
        + (_monthly_period_end.month - _monthly_period_start.month) + 1,
    )
    _monthly_compare_label = "전월 대비" if _monthly_span_months == 1 else "이전 기간 대비"
    _monthly_compare_caption = "전월 비교" if _monthly_span_months == 1 else f"이전 {_monthly_span_months}개월 비교"
    _monthly_period_token = f"{_monthly_period_start:%Y%m%d}_{_monthly_period_end:%Y%m%d}"
    st.caption(
        f"조회 기간 {_monthly_period_start:%Y-%m-%d} ~ {_monthly_period_end:%Y-%m-%d} · "
        f"{_monthly_compare_caption} {_monthly_prev_start:%Y-%m-%d} ~ {_monthly_prev_end:%Y-%m-%d}"
    )

    try:
        st.query_params["menu"] = "monthly"
        st.query_params["year"] = str(int(monthly_year))
        st.query_params["month"] = str(int(monthly_month))
        st.query_params["send_type"] = monthly_send_type
    except Exception:
        pass

    # 상품 RAW는 채널 유형이 비어 있는 경우가 있어 발송 RAW와 날짜·시간·소재로 연결합니다.
    _monthly_products_source = _monthly_filter_send_type(products, monthly_send_type, sends)
    _monthly_sends_source = _monthly_filter_send_type(sends, monthly_send_type)
    monthly_bundle = _menu_cache_get(
        "monthly_performance_bundle_v10_target_new_classification",
        (
            int(monthly_year), int(monthly_month), monthly_send_type,
            _monthly_period_start.strftime("%Y-%m-%d"),
            _monthly_period_end.strftime("%Y-%m-%d"),
        ),
        lambda: _build_monthly_performance_bundle_range(
            _monthly_products_source, _monthly_sends_source, overall_performance,
            _monthly_period_start, _monthly_period_end
        ),
        max_entries=72,
    )
    # 채널 실적 비중은 발송유형 필터 전 전체 발송 데이터에서 계산합니다.
    # 전체/MMS 선택 시 MMS 비중, RCS 선택 시 RCS 비중을 표시합니다.
    _monthly_share_channel = "RCS" if monthly_send_type == "RCS" else "MMS"
    _monthly_share_label = f"{_monthly_share_channel} 실적 비중"
    _monthly_all_share_rows = _date_range_rows(sends, _monthly_period_start, _monthly_period_end)
    _monthly_all_prev_share_rows = _date_range_rows(sends, _monthly_prev_start, _monthly_prev_end)
    monthly_bundle["mms"] = _monthly_mms_share_stats_range(
        _monthly_all_share_rows, overall_performance, _monthly_period_start, _monthly_period_end,
        channel=_monthly_share_channel,
    )
    monthly_bundle["previous_mms"] = _monthly_mms_share_stats_range(
        _monthly_all_prev_share_rows, overall_performance, _monthly_prev_start, _monthly_prev_end,
        channel=_monthly_share_channel,
    )

    mp = monthly_bundle["products"].copy()
    ms = monthly_bundle["sends"].copy()
    if monthly_send_type == "RCS" and not ms.empty and mp.empty:
        st.warning(
            "RCS 발송 실적은 확인되지만 상품 시트에서 RCS로 식별 가능한 상품 행이 없습니다. "
            "상품 RAW의 '유형/발송유형'이나 소재 시트와 연결할 수 있는 발송일·시간대를 확인해주세요. "
            "상품·카테고리 데이터를 임의로 MMS에서 가져오지는 않습니다."
        )
    metrics = monthly_bundle["metrics"]
    prev_metrics = monthly_bundle["previous_metrics"]
    has_previous = not monthly_bundle["previous_sends"].empty or not monthly_bundle["previous_products"].empty

    if mp.empty and ms.empty:
        st.info("선택한 기간의 상품 또는 소재 데이터가 없습니다.")
        st.stop()

    st.markdown(
        """
        <style>
          .monthly-target-card{border:1px solid #dfe4ec;border-radius:11px;background:#fff;
            padding:12px 14px;min-height:132px;box-shadow:0 2px 8px rgba(25,42,70,.035)}
          .monthly-target-title{font-size:15px;font-weight:900;color:#334155;margin-bottom:9px}
          .monthly-target-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
          .monthly-target-label{font-size:12px;color:#64748b;font-weight:750}
          .monthly-target-value{font-size:19px;color:#111827;font-weight:900;margin-top:2px}
          .monthly-target-delta{font-size:12px;font-weight:850;margin-top:3px;white-space:nowrap}
          .monthly-op-card{border:1px solid #dfe4ec;border-radius:11px;background:#fff;
            padding:13px 15px;min-height:154px;box-shadow:0 2px 8px rgba(25,42,70,.035)}
          .monthly-op-title{font-size:16px;font-weight:900;color:#111827;margin-bottom:9px}
          .monthly-op-main{font-size:23px;font-weight:900;color:#111827;margin-bottom:10px}
          .monthly-op-row{display:flex;justify-content:space-between;gap:10px;padding:5px 0;
            border-top:1px solid #edf0f4;font-size:13px;color:#475569}
          .monthly-op-row b{color:#111827}
          .monthly-insight-card{border:1px solid #dfe4ec;border-radius:11px;background:#fff;
            padding:13px 15px;min-height:122px;box-shadow:0 2px 8px rgba(25,42,70,.035)}
          .monthly-insight-title{font-size:15px;font-weight:900;margin-bottom:7px;color:#111827}
          .monthly-insight-line{font-size:13px;line-height:1.6;color:#475569}
        </style>
        """,
        unsafe_allow_html=True,
    )

    def _monthly_money_display(value: float) -> str:
        value = float(value or 0)
        if abs(value) >= 100_000_000:
            return f"{value / 100_000_000:.2f}억원"
        if abs(value) >= 10_000:
            return f"{value / 10_000:,.0f}만원"
        return f"{value:,.0f}원"

    def _monthly_delta(metric_name: str, pp: bool = False) -> str:
        if not has_previous:
            return "-"
        return weekly_delta(metrics.get(metric_name, 0), prev_metrics.get(metric_name, 0), pp=pp)

    mms = monthly_bundle["mms"]
    prev_mms = monthly_bundle["previous_mms"]
    mms_delta = (
        weekly_delta(mms["share"], prev_mms["share"], pp=True)
        if mms.get("available") and prev_mms.get("available") else "-"
    )
    mms_share_text = f'{float(mms["share"])*100:.1f}%' if mms.get("available") else "-"

    st.markdown('<div class="subsection-title">핵심 실적</div>', unsafe_allow_html=True)
    monthly_cards = [
        ("발송횟수", f'{int(metrics["발송횟수"]):,}회', _monthly_delta("발송횟수")),
        ("상품수", f'{int(metrics["상품수"]):,}건', _monthly_delta("상품수")),
        ("발송건수", f'{int(metrics["발송건수"]):,}', _monthly_delta("발송건수")),
        ("주문건수", f'{int(metrics["주문건수"]):,}건', _monthly_delta("주문건수")),
        ("주문금액", _monthly_money_display(metrics["주문금액"]), _monthly_delta("주문금액")),
        ("CTR", f'{metrics["CTR"]*100:.1f}%', _monthly_delta("CTR", pp=True)),
        ("CVR", f'{metrics["CVR"]*100:.1f}%', _monthly_delta("CVR", pp=True)),
        ("객단가", f'{int(metrics["객단가"]):,}원', _monthly_delta("객단가")),
        ("SPM", f'{metrics["SPM"]:.1f}', _monthly_delta("SPM")),
    ]
    if monthly_v2:
        monthly_cards.append((_monthly_share_label, mms_share_text, mms_delta))
    for _monthly_card_row in [monthly_cards[:5], monthly_cards[5:]]:
        _monthly_card_cols = st.columns(len(_monthly_card_row))
        for _monthly_card_col, (label, value, delta) in zip(_monthly_card_cols, _monthly_card_row):
            with _monthly_card_col:
                st.markdown(
                    f'<div class="metric-card weekly-kpi-card"><div class="metric-label">{label}</div>'
                    '<div class="weekly-kpi-value-row">'
                    f'<div class="metric-value">{value}</div>'
                    f'<div class="metric-delta {weekly_delta_class(delta)}">{_monthly_compare_label} {delta}</div>'
                    '</div></div>',
                    unsafe_allow_html=True,
                )

    mms = monthly_bundle["mms"]
    prev_mms = monthly_bundle["previous_mms"]
    mms_delta = (
        weekly_delta(mms["share"], prev_mms["share"], pp=True)
        if mms.get("available") and prev_mms.get("available") else "-"
    )
    mms_share_text = f'{float(mms["share"])*100:.1f}%' if mms.get("available") else "-"
    mms_share_pct = float(mms["share"]) * 100 if mms.get("available") else 0.0
    mms_donut_radius = 52
    mms_donut_circumference = 2 * math.pi * mms_donut_radius
    mms_donut_progress = min(max(mms_share_pct, 0.0), 100.0)
    mms_donut_offset = mms_donut_circumference * (1 - mms_donut_progress / 100.0)
    mms_amount_display = f'{int(float(mms.get("amount", 0))):,}원'
    overall_amount_display = (
        f'{int(float(mms.get("total_amount", 0))):,}원' if mms.get("available") else "-"
    )

    monthly_mix = _weekly_operation_mix(mp)
    previous_monthly_mix = (
        _weekly_operation_mix(monthly_bundle["previous_products"])
        if not monthly_bundle["previous_products"].empty else None
    )

    def _monthly_mix_delta(name: str) -> str:
        if previous_monthly_mix is None or previous_monthly_mix.get("total", 0) <= 0:
            return "-"
        return weekly_delta(
            monthly_mix[name]["share"],
            previous_monthly_mix[name]["share"],
            pp=True,
        )

    monthly_mix_unclassified = int(monthly_mix.get("미분류", 0))
    monthly_mix_note = (
        f'<div class="weekly-breakdown-sub">총 편성건수 {monthly_mix["total"]:,}건 / 미분류 {monthly_mix_unclassified:,}건</div>'
        if monthly_mix_unclassified > 0
        else f'<div class="weekly-breakdown-sub">총 편성건수 {monthly_mix["total"]:,}건 기준</div>'
    )

    if monthly_v2:
        pass
    else:
        breakdown_left, breakdown_right = st.columns(2)
        with breakdown_left:
            st.markdown(
                f'''
                <div class="metric-card weekly-breakdown-card weekly-mms-share-card">
                    <div class="metric-label">MMS 실적 비중</div>
                    <div class="weekly-mms-share-layout">
                        <div class="weekly-mms-donut-wrap">
                            <div class="weekly-mms-donut">
                                <svg viewBox="0 0 140 140" aria-hidden="true">
                                    <circle cx="70" cy="70" r="{mms_donut_radius}" fill="none" stroke="#e5e7eb" stroke-width="14"></circle>
                                    <circle cx="70" cy="70" r="{mms_donut_radius}" fill="none" stroke="#2f6fec" stroke-width="14" stroke-linecap="round"
                                        stroke-dasharray="{mms_donut_circumference:.2f}"
                                        stroke-dashoffset="{mms_donut_offset:.2f}"></circle>
                                </svg>
                                <div class="weekly-mms-donut-center">
                                    <div class="weekly-mms-donut-value">{mms_share_text}</div>
                                    <div class="weekly-mms-donut-label">MMS 실적 비중</div>
                                </div>
                            </div>
                        </div>
                        <div class="weekly-mms-info">
                            <div>
                                <div class="weekly-mms-amount-label">MMS 주문금액</div>
                                <div class="weekly-mms-amount-value">{mms_amount_display}</div>
                            </div>
                            <div>
                                <div class="weekly-mms-amount-label">전체 주문금액</div>
                                <div class="weekly-mms-amount-value">{overall_amount_display}</div>
                            </div>
                            <div class="metric-delta {weekly_delta_class(mms_delta)}">{_monthly_compare_label} {mms_delta}</div>
                        </div>
                    </div>
                </div>
                ''',
                unsafe_allow_html=True,
            )

        with breakdown_right:
            rerun_delta = _monthly_mix_delta("재편성")
            similar_delta = _monthly_mix_delta("유사신규")
            new_delta = _monthly_mix_delta("신규")
            st.markdown(
                f'''
                <div class="metric-card weekly-breakdown-card">
                    <div class="metric-label">상품 편성 구성 <span style="font-weight:500; color:var(--muted);">(편성건수 기준)</span></div>
                    <div class="weekly-mix-grid">
                        <div class="weekly-mix-item">
                            <div class="weekly-mix-name">재편성</div>
                            <div class="weekly-mix-value">{monthly_mix["재편성"]["share"]*100:.1f}%</div>
                            <div class="weekly-mix-meta">{monthly_mix["재편성"]["count"]:,}건</div>
                            <div class="weekly-mix-meta {weekly_delta_class(rerun_delta)}">{_monthly_compare_label} {rerun_delta}</div>
                        </div>
                        <div class="weekly-mix-item">
                            <div class="weekly-mix-name">유사신규 / 신규(타겟)</div>
                            <div class="weekly-mix-value">{monthly_mix["유사신규"]["share"]*100:.1f}%</div>
                            <div class="weekly-mix-meta">{monthly_mix["유사신규"]["count"]:,}건</div>
                            <div class="weekly-mix-meta {weekly_delta_class(similar_delta)}">{_monthly_compare_label} {similar_delta}</div>
                        </div>
                        <div class="weekly-mix-item">
                            <div class="weekly-mix-name">신규</div>
                            <div class="weekly-mix-value">{monthly_mix["신규"]["share"]*100:.1f}%</div>
                            <div class="weekly-mix-meta">{monthly_mix["신규"]["count"]:,}건</div>
                            <div class="weekly-mix-meta {weekly_delta_class(new_delta)}">{_monthly_compare_label} {new_delta}</div>
                        </div>
                    </div>
                    {monthly_mix_note}
                </div>
                ''',
                unsafe_allow_html=True,
            )

    st.markdown('<div class="subsection-title">주차별 실적 추이</div>', unsafe_allow_html=True)
    trend_left, trend_right = st.columns(2)
    with trend_left:
        st.plotly_chart(
            _monthly_apply_hover_style(_weekly_black_plotly_text(monthly_bundle["amount_chart"])),
            use_container_width=True, config={"displayModeBar": False},
        )
    with trend_right:
        st.plotly_chart(
            _monthly_apply_hover_style(_weekly_black_plotly_text(monthly_bundle["rate_chart"])),
            use_container_width=True, config={"displayModeBar": False},
        )

    st.markdown('<div class="subsection-title">일자별 실적 추이</div>', unsafe_allow_html=True)
    daily_trend_left, daily_trend_right = st.columns(2)
    with daily_trend_left:
        st.plotly_chart(
            _monthly_apply_hover_style(_weekly_black_plotly_text(monthly_bundle["daily_amount_chart"])),
            use_container_width=True, config={"displayModeBar": False},
        )
    with daily_trend_right:
        st.plotly_chart(
            _monthly_apply_hover_style(_weekly_black_plotly_text(monthly_bundle["daily_rate_chart"])),
            use_container_width=True, config={"displayModeBar": False},
        )

    # 주간실적과 동일한 발송 소재·문구·상품 실적 캐러셀을 선택 월 전체 발송 기준으로 표시합니다.
    render_monthly_send_carousel(
        mp, ms, messages, int(monthly_year), f"{monthly_month}_{_monthly_period_token}",
        monthly_v2=monthly_v2, send_type=monthly_send_type,
    )

    st.markdown('<div class="subsection-title">타겟별 성과</div>', unsafe_allow_html=True)
    monthly_target_cols = st.columns(4)
    for target_col, target, prev_target in zip(
        monthly_target_cols, monthly_bundle["targets"], monthly_bundle["previous_targets"]
    ):
        ctr_text = f'{target["ctr"]*100:.1f}%' if target["ctr"] is not None else "-"
        spm_text = f'{target["spm"]:.1f}' if target["spm"] is not None else "-"
        ctr_delta = (
            weekly_delta(target["ctr"], prev_target["ctr"], pp=True)
            if target["ctr"] is not None and prev_target["ctr"] is not None else "-"
        )
        spm_delta = (
            weekly_delta(target["spm"], prev_target["spm"])
            if target["spm"] is not None and prev_target["spm"] is not None else "-"
        )
        amount_delta = (
            weekly_delta(target["amount"], prev_target["amount"])
            if has_previous else "-"
        )
        with target_col:
            st.markdown(
                f'''
                <div class="monthly-target-card">
                  <div class="monthly-target-title">{target["label"]}</div>
                  <div class="monthly-target-grid">
                    <div><div class="monthly-target-label">CTR</div><div class="monthly-target-value">{ctr_text}</div>
                      <div class="monthly-target-delta {weekly_delta_class(ctr_delta)}">{ctr_delta}</div></div>
                    <div><div class="monthly-target-label">SPM</div><div class="monthly-target-value">{spm_text}</div>
                      <div class="monthly-target-delta {weekly_delta_class(spm_delta)}">{spm_delta}</div></div>
                    <div><div class="monthly-target-label">주문금액</div><div class="monthly-target-value" style="font-size:16px;">{_monthly_money_display(target["amount"])}</div>
                      <div class="monthly-target-delta {weekly_delta_class(amount_delta)}">{amount_delta}</div></div>
                  </div>
                </div>
                ''',
                unsafe_allow_html=True,
            )

    operation = monthly_bundle["operation"].copy()
    st.markdown('<div class="subsection-title">상품 구성 · 성과 구간</div>', unsafe_allow_html=True)
    operation_cols = st.columns(3)
    for op_col, (_, row) in zip(operation_cols, operation.iterrows()):
        with op_col:
            st.markdown(
                f'''
                <div class="monthly-op-card">
                  <div class="monthly-op-title">{row["구분"]}</div>
                  <div class="monthly-op-main">{int(row["전체"]):,}건 <span style="font-size:15px;color:#64748b;">{row["전체 비중"]*100:.1f}%</span></div>
                  <div class="monthly-op-row"><span>300만원 이상</span><b>{int(row["300만원 이상"]):,}건 · {row["300만원 이상 비중"]*100:.1f}%</b></div>
                  <div class="monthly-op-row"><span>100만원 미만</span><b>{int(row["100만원 미만"]):,}건 · {row["100만원 미만 비중"]*100:.1f}%</b></div>
                  <div class="monthly-op-row"><span>상품당 주문금액</span><b>{_monthly_money_display(row["평균금액"])}</b></div>
                </div>
                ''',
                unsafe_allow_html=True,
            )

    _operation_view = operation.copy()
    for _pct_col in ["전체 비중", "300만원 이상 비중", "100만원 미만 비중"]:
        _operation_view[_pct_col] = _operation_view[_pct_col].map(lambda value: f"{float(value)*100:.1f}%")
    for _count_col in ["전체", "300만원 이상", "100만원 미만"]:
        _operation_view[_count_col] = _operation_view[_count_col].map(lambda value: f"{int(value):,}건")
    for _money_col in ["주문금액", "평균금액"]:
        _operation_view[_money_col] = _operation_view[_money_col].map(lambda value: f"{float(value):,.0f}원")
    selectable_dataframe(
        clean_identifier_columns(_operation_view.rename(columns={"평균금액": "상품당 주문금액"})),
        key=f"monthly_operation_{monthly_year}_{monthly_month}_{_monthly_period_token}",
        use_container_width=True, hide_index=True,
    )

    st.markdown('<div class="subsection-title">주요 소카테고리</div>', unsafe_allow_html=True)
    categories = monthly_bundle["categories"].copy()
    if categories.empty:
        st.info("선택 기간의 소카테고리 데이터가 없습니다.")
    else:
        category_chart_col, category_table_col = st.columns([1.05, 1])
        with category_chart_col:
            category_custom = [
                [
                    int(row.get("상품수", 0) or 0),
                    float(row.get("상품 비중", 0) or 0) * 100,
                    float(row.get("주문 비중", 0) or 0) * 100,
                    float(row.get("평균금액", 0) or 0),
                ]
                for _, row in categories.iterrows()
            ]
            category_chart = go.Figure(go.Bar(
                x=categories["주문금액"] / 1_000_000,
                y=categories["소카테고리"], orientation="h",
                marker_color="#5b8def",
                text=[f"{value/1_000_000:.1f}백만원" for value in categories["주문금액"]],
                textposition="outside", customdata=category_custom,
                hovertemplate=(
                    "<b>%{y}</b><br>────────────────────────"
                    "<br><b>항목&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;값</b>"
                    "<br>주문금액&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;%{x:.1f}백만원"
                    "<br>상품수&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;%{customdata[0]:,.0f}건"
                    "<br>상품 비중&nbsp;&nbsp;&nbsp;&nbsp;%{customdata[1]:.1f}%"
                    "<br>주문 비중&nbsp;&nbsp;&nbsp;&nbsp;%{customdata[2]:.1f}%"
                    "<br>상품당 주문금액&nbsp;%{customdata[3]:,.0f}원<extra></extra>"
                ),
            ))
            category_chart.update_layout(
                title=dict(text="소카테고리 주문금액 TOP10", x=.5, xanchor="center"),
                height=430, margin=dict(l=30, r=80, t=55, b=45), plot_bgcolor="#fff",
                xaxis=dict(title="주문금액(백만원)", rangemode="tozero", gridcolor="#e5e7eb"),
                yaxis=dict(autorange="reversed"), showlegend=False,
                hoverlabel=_monthly_hoverlabel_style(), hovermode="closest",
            )
            st.plotly_chart(_weekly_black_plotly_text(category_chart), use_container_width=True, config={"displayModeBar": False})
        with category_table_col:
            category_view = categories.copy()
            category_view["상품 비중"] = category_view["상품 비중"].map(lambda value: f"{value*100:.1f}%")
            category_view["주문 비중"] = category_view["주문 비중"].map(lambda value: f"{value*100:.1f}%")
            category_view["상품수"] = category_view["상품수"].map(lambda value: f"{int(value):,}건")
            for _money_col in ["주문금액", "평균금액"]:
                category_view[_money_col] = category_view[_money_col].map(lambda value: f"{float(value):,.0f}원")
            selectable_dataframe(
                clean_identifier_columns(category_view.rename(columns={"평균금액": "상품당 주문금액"})),
                key=f"monthly_category_{monthly_year}_{monthly_month}_{_monthly_period_token}",
                use_container_width=True, hide_index=True, height=430,
            )

    st.markdown('<div class="subsection-title">TOP 상품 · 주차별 상품</div>', unsafe_allow_html=True)
    if mp.empty:
        st.info("선택 기간의 상품 실적 데이터가 없습니다.")
    else:
        _monthly_top_rows = mp.copy()
        _monthly_top_rows["_monthly_week_start"] = _monthly_week_start_series(_monthly_top_rows)
        _monthly_top_rows["_monthly_week_label"] = _monthly_week_label_series(_monthly_top_rows)
        _monthly_top_weeks = (
            _monthly_top_rows[["_monthly_week_start", "_monthly_week_label"]]
            .dropna(subset=["_monthly_week_start"])
            .drop_duplicates()
            .sort_values("_monthly_week_start", kind="stable")
        )
        _monthly_top_labels = ["전체"] + _monthly_top_weeks["_monthly_week_label"].tolist()
        _monthly_top_tabs = st.tabs(_monthly_top_labels)

        def _render_monthly_top_table(
            _rows: pd.DataFrame,
            _tab_key: str,
            _show_all: bool = False,
        ):
            _top_products = _monthly_top_products(_rows, top_n=None if _show_all else 10)
            if _top_products.empty:
                st.info("해당 주차의 상품 실적 데이터가 없습니다.")
                return
            _top_view = clean_identifier_columns(_top_products.copy())
            if monthly_v2:
                _top_view = _top_view.drop(
                    columns=[c for c in ["구분", "재편성 여부", "재편성"] if c in _top_view.columns]
                )
            _top_view["발송횟수"] = _top_view["발송횟수"].map(lambda value: f"{int(value):,}회")
            for _money_col in ["주문금액", "평균금액"]:
                _top_view[_money_col] = _top_view[_money_col].map(lambda value: f"{float(value):,.0f}원")
            _top_view = _top_view.rename(columns={"평균금액": "1회 주문금액"})
            selectable_dataframe(
                _top_view,
                key=(
                    f"monthly_top_products_{monthly_year}_{monthly_month}_"
                    f"{monthly_send_type}_{_monthly_period_token}_{_tab_key}"
                ),
                use_container_width=True, hide_index=True, height=420,
            )

        with _monthly_top_tabs[0]:
            st.caption("선택 월의 주문금액 TOP10 상품입니다.")
            _render_monthly_top_table(_monthly_top_rows, "all")
        for _top_tab, (_, _top_week) in zip(
            _monthly_top_tabs[1:], _monthly_top_weeks.iterrows()
        ):
            _top_week_label = str(_top_week["_monthly_week_label"])
            with _top_tab:
                st.caption(f"{_top_week_label}에 발송된 전체 상품입니다.")
                _render_monthly_top_table(
                    _monthly_top_rows[
                        _monthly_top_rows["_monthly_week_start"].eq(_top_week["_monthly_week_start"])
                    ].copy(),
                    _top_week_label,
                    _show_all=True,
                )

    if not monthly_v2:
        st.markdown('<div class="subsection-title">월간 성과 요약</div>', unsafe_allow_html=True)
        trend = monthly_bundle["trend"]
        best_week = trend.loc[trend["주문금액"].idxmax()] if not trend.empty else None
        worst_week = trend.loc[trend["주문금액"].idxmin()] if not trend.empty else None
        valid_targets = [item for item in monthly_bundle["targets"] if item.get("amount", 0) > 0]
        best_target = max(valid_targets, key=lambda item: item["amount"]) if valid_targets else None
        high_total = int(operation["300만원 이상"].sum()) if not operation.empty else 0
        low_total = int(operation["100만원 미만"].sum()) if not operation.empty else 0
        lowest_category = categories.iloc[-1]["소카테고리"] if not categories.empty else "소카테고리"

        insight_cols = st.columns(3)
        rise_lines = [
            f'{best_week["주차"]} 주문금액 {_monthly_money_display(best_week["주문금액"])}로 월 최고' if best_week is not None else "주차별 데이터 없음",
            f'{best_target["label"]} 주문금액 {_monthly_money_display(best_target["amount"])}로 타겟 중 최고' if best_target else "타겟별 데이터 없음",
            f"300만원 이상 상품 {high_total:,}건 운영",
        ]
        decline_lines = [
            f'{worst_week["주차"]} 주문금액 {_monthly_money_display(worst_week["주문금액"])}로 월 최저' if worst_week is not None else "주차별 데이터 없음",
            f"100만원 미만 상품 {low_total:,}건으로 저성과 상품 비중 점검 필요",
        ]
        if has_previous:
            ctr_change = float(metrics.get("CTR", 0) or 0) - float(prev_metrics.get("CTR", 0) or 0)
            if ctr_change > 0:
                rise_lines.append(f'CTR {_monthly_compare_label} {_monthly_delta("CTR", pp=True)}')
            elif ctr_change < 0:
                decline_lines.append(f'CTR {_monthly_compare_label} {_monthly_delta("CTR", pp=True)}')
        else:
            decline_lines.append(f"{_monthly_compare_label.replace(' 대비', '')} 데이터 없음")

        insight_contents = [
            (
                "성과 상승 요인",
                rise_lines,
            ),
            (
                "성과 하락 요인",
                decline_lines,
            ),
            (
                "다음 달 점검 항목",
                [
                    "재편성·유사신규·신규별 300만원 이상 상품 비중 확대 검토",
                    "100만원 미만 상품의 가격·타겟·운영 간격 재점검",
                    f"{lowest_category} 등 하위 소카테고리 상품 구성 점검",
                ],
            ),
        ]
        for col, (title, lines) in zip(insight_cols, insight_contents):
            with col:
                st.markdown(
                    '<div class="monthly-insight-card">'
                    f'<div class="monthly-insight-title">{title}</div>'
                    + "".join(f'<div class="monthly-insight-line">• {line}</div>' for line in lines)
                    + '</div>',
                    unsafe_allow_html=True,
                )


# ─────────────────────────────────────────────────────────────────────────────
# 쿠폰 사용 현황
# ─────────────────────────────────────────────────────────────────────────────
elif menu == "쿠폰사용현황":
    st.markdown('<div class="section-title">🎟️ 쿠폰 사용 현황</div>', unsafe_allow_html=True)
    st.caption(
        "상품 시트의 상품쿠폰적용(5000)·상품쿠폰적용(3000)·상품쿠폰적용(나머지)로 "
        "쿠폰 건수·유형별 비중을 집계하고, 상품별 멤버십혜택가×전체 쿠폰 사용건수로 쿠폰 사용 주문금액을 계산합니다."
    )

    coupon_rows, coupon_missing_columns, coupon_revenue_column = _coupon_dashboard_prepare(products)
    if coupon_missing_columns:
        st.warning("상품 시트에서 쿠폰 현황 컬럼을 찾을 수 없습니다: " + ", ".join(coupon_missing_columns))
        st.stop()
    if coupon_rows.empty:
        st.info("쿠폰 사용 현황을 표시할 상품 데이터가 없습니다.")
        st.stop()

    coupon_dates = pd.to_datetime(coupon_rows["_date"], errors="coerce").dropna()
    if coupon_dates.empty:
        st.info("쿠폰 현황을 집계할 발송일 데이터가 없습니다.")
        st.stop()
    coupon_min_date, coupon_max_date = coupon_dates.min().date(), coupon_dates.max().date()

    coupon_filter_cols = st.columns([2.1, 1, 1, 1, 1, 1.6])
    with coupon_filter_cols[0]:
        coupon_date_range = st.date_input(
            "조회 기간", value=(coupon_min_date, coupon_max_date),
            min_value=coupon_min_date, max_value=coupon_max_date,
            format="YYYY-MM-DD", key="coupon_date_range",
        )

    def _coupon_filter_options(column: str) -> list[str]:
        if column not in coupon_rows.columns:
            return []
        values = [clean_identifier_value(value) for value in coupon_rows[column].dropna().tolist()]
        return sorted({value for value in values if value})

    with coupon_filter_cols[1]:
        coupon_channel = st.selectbox(
            "발송 유형", ["전체", "MMS", "RCS"], index=0,
            key="coupon_channel_filter_v2",
        )
    with coupon_filter_cols[2]:
        coupon_genders = st.multiselect(
            "성별", _coupon_filter_options("성별"), placeholder="전체", key="coupon_gender_filter",
        )
    with coupon_filter_cols[3]:
        coupon_ages = st.multiselect(
            "연령", _coupon_filter_options("연령"), placeholder="전체", key="coupon_age_filter",
        )
    with coupon_filter_cols[4]:
        coupon_segs = st.multiselect(
            "SEG", _coupon_filter_options("SEG"), placeholder="전체", key="coupon_seg_filter",
        )
    with coupon_filter_cols[5]:
        coupon_product_search = st.text_input(
            "상품명 검색", placeholder="상품명 입력", key="coupon_product_search",
        ).strip()

    if not isinstance(coupon_date_range, (tuple, list)) or len(coupon_date_range) != 2:
        st.info("조회 시작일과 종료일을 모두 선택해 주세요.")
        st.stop()
    coupon_start_ts, coupon_end_ts = (
        pd.Timestamp(coupon_date_range[0]).normalize(),
        pd.Timestamp(coupon_date_range[1]).normalize(),
    )
    if coupon_start_ts > coupon_end_ts:
        st.warning("조회기간의 시작일이 종료일보다 늦습니다.")
        st.stop()

    coupon_work = coupon_rows[
        pd.to_datetime(coupon_rows["_date"], errors="coerce").dt.normalize()
        .between(coupon_start_ts, coupon_end_ts)
    ].copy()
    if coupon_channel != "전체":
        coupon_work = coupon_work[coupon_work["발송 유형"].eq(coupon_channel)].copy()
    for column, selected_values in [
        ("성별", coupon_genders), ("연령", coupon_ages), ("SEG", coupon_segs),
    ]:
        if selected_values and column in coupon_work.columns:
            coupon_work = coupon_work[
                coupon_work[column].map(clean_identifier_value).isin(selected_values)
            ].copy()
    if coupon_product_search and "상품명" in coupon_work.columns:
        coupon_work = coupon_work[
            coupon_work["상품명"].fillna("").astype(str).str.contains(
                coupon_product_search, case=False, regex=False,
            )
        ].copy()
    if coupon_work.empty:
        st.info("선택한 조건에 해당하는 쿠폰 데이터가 없습니다.")
        st.stop()

    # All metrics are computed from the currently filtered product rows.
    coupon_work["_coupon_all"] = "전체"
    coupon_totals = _coupon_dashboard_aggregate(coupon_work, ["_coupon_all"]).iloc[0]
    use_orders_valid = pd.notna(coupon_totals["쿠폰 사용 주문건수"])
    use_amount_valid = pd.notna(coupon_totals["쿠폰 사용 주문금액"])
    st.markdown('<div class="subsection-title">핵심 지표</div>', unsafe_allow_html=True)
    if coupon_revenue_column is None:
        st.caption("※ 쿠폰 사용 주문금액은 상품별 멤버십혜택가 × 쿠폰 적용건수 합계로 계산한 값입니다.")
    def _coupon_kpi_int(value, unit="건"):
        return f"{float(value):,.0f}{unit}" if pd.notna(value) else "—"
    def _coupon_kpi_pct(value):
        return f"{float(value):.1f}%" if pd.notna(value) else "—"

    coupon_cards = [
        ("전체 주문건수", _coupon_kpi_int(coupon_totals["주문건수"])),
        ("쿠폰 사용 주문건수", _coupon_kpi_int(coupon_totals["쿠폰 사용 주문건수"])),
        ("쿠폰 사용률", _coupon_kpi_pct(coupon_totals["쿠폰 사용률"])),
        ("전체 주문금액", _coupon_kpi_int(coupon_totals["주문금액"], "원")),
        ("쿠폰 사용 주문금액", _coupon_kpi_int(coupon_totals["쿠폰 사용 주문금액"], "원")),
        ("쿠폰 미사용 주문금액", _coupon_kpi_int(coupon_totals["쿠폰 미사용 주문금액"], "원")),
    ]
    coupon_card_cols = st.columns(3)
    for index, (label, value) in enumerate(coupon_cards):
        with coupon_card_cols[index % 3]:
            st.markdown(
                f'<div class="metric-card weekly-kpi-card" style="margin-bottom:10px">'
                f'<div class="metric-label">{label}</div>'
                f'<div class="metric-value">{value}</div></div>',
                unsafe_allow_html=True,
            )

    if not use_orders_valid:
        st.warning(
            "일부 상품에서 쿠폰 적용건수 합계가 주문건수를 초과합니다. "
            "쿠폰 적용건수는 표시하지만 주문 단위 사용률·미사용 주문건수는 계산하지 않습니다."
        )
    else:
        st.caption(
            "쿠폰 사용 주문건수·사용률은 5천원/3천원/기타 쿠폰 적용건수가 "
            "서로 중복되지 않는 주문 단위 건수라는 전제로 계산됩니다. "
            "쿠폰 적용건수 합계가 주문건수를 초과하는 행은 집계에서 자동 차단합니다."
        )
    st.caption(
        "쿠폰 사용 주문금액 = 상품별 멤버십혜택가 × (5천원+3천원+기타 쿠폰 사용건수) 합계 · "
        "쿠폰 미사용 주문금액 = 원본 주문금액 − 쿠폰 사용 주문금액. "
        "쿠폰 5천원·3천원 할인액은 차감하지 않습니다. "
        "실제 주문별 수량·결제금액과는 차이가 날 수 있습니다."
    )
    if not use_amount_valid:
        st.warning("일부 상품의 멤버십혜택가가 없어 쿠폰 사용·미사용 주문금액을 계산할 수 없습니다.")
    elif (coupon_work["쿠폰 미사용 주문금액"].dropna() < 0).any():
        st.warning(
            "일부 상품에서 혜택가×쿠폰 적용건수가 원본 주문금액을 초과하여 "
            "쿠폰 미사용 주문금액이 음수입니다. 입력 데이터와 계산 기준을 확인해 주세요."
        )
    st.caption(
        "쿠폰 미사용 주문금액 = 전체 주문금액 − 쿠폰 사용 주문금액 · "
        "쿠폰 매출 비중 = 쿠폰 사용 주문금액 ÷ 전체 주문금액"
    )

    st.markdown('<div class="subsection-title">월별 · 주차별 · 일별 현황</div>', unsafe_allow_html=True)
    coupon_period = st.radio(
        "조회 단위", ["월별", "주차별", "일별"], horizontal=True,
        key="coupon_dashboard_period", label_visibility="collapsed",
    )
    coupon_work["_coupon_month_key"] = coupon_work["_date"].dt.strftime("%Y-%m")
    # Calendar week starts on Monday and ends on Sunday, even across months.
    coupon_work["_coupon_week_key"] = coupon_work["_date"].dt.to_period("W-SUN").dt.start_time
    coupon_work["_coupon_day_key"] = coupon_work["_date"].dt.normalize()
    coupon_period_key = {
        "월별": "_coupon_month_key", "주차별": "_coupon_week_key", "일별": "_coupon_day_key",
    }[coupon_period]
    coupon_period_data = _coupon_dashboard_aggregate(coupon_work, [coupon_period_key]).sort_values(
        coupon_period_key, kind="stable",
    ).reset_index(drop=True)
    if coupon_period == "월별":
        coupon_period_data["기간"] = coupon_period_data[coupon_period_key].astype(str).str.replace("-", "년 ", n=1) + "월"
    elif coupon_period == "주차별":
        coupon_period_data["기간"] = coupon_period_data[coupon_period_key].map(
            lambda date: f'{pd.Timestamp(date):%Y.%m.%d}~{pd.Timestamp(date)+pd.Timedelta(days=6):%m.%d}'
        )
    else:
        coupon_period_data["기간"] = coupon_period_data[coupon_period_key].dt.strftime("%Y-%m-%d")

    # On long daily ranges, keep the table complete but only show recent chart labels.
    coupon_chart_data = coupon_period_data.tail(45) if coupon_period == "일별" else coupon_period_data
    coupon_chart, coupon_has_revenue = _coupon_dashboard_chart(
        coupon_chart_data, coupon_chart_data["기간"].tolist(),
        estimated=coupon_revenue_column is None,
    )
    st.plotly_chart(coupon_chart, use_container_width=True, config={"displayModeBar": False})
    if coupon_period == "일별" and len(coupon_period_data) > 45:
        st.caption("일별 그래프는 가독성을 위해 최근 45일만 표시하며, 아래 표에는 선택 기간의 전체 일자를 표시합니다.")
    if not coupon_has_revenue:
        st.caption("계산 가능한 쿠폰 사용 주문금액이 없어 유형별 쿠폰 적용건수 그래프로 대체했습니다.")

    coupon_period_display = _coupon_dashboard_display(coupon_period_data, ["기간"])
    st.dataframe(
        _coupon_dashboard_style(coupon_period_display),
        use_container_width=True, hide_index=True,
        height=min(520, 45 + len(coupon_period_display) * 35),
    )
    st.caption("주차는 월요일~일요일 기준이며, 선택한 날짜 범위 안에 포함된 실적만 집계합니다. 비율은 각 기간의 합계값을 기준으로 재계산합니다.")

    st.markdown('<div class="subsection-title">쿠폰 유형별 사용 현황</div>', unsafe_allow_html=True)
    coupon_type_rows = [
        {"쿠폰 유형": name, "적용건수": coupon_totals[amount_col], "적용 비중": coupon_totals[share_col]}
        for name, amount_col, share_col in [
            ("5천원 쿠폰", "오천원적용", "5천원 비중"),
            ("3천원 쿠폰", "삼천원적용", "3천원 비중"),
            ("기타 쿠폰", "기타적용", "그 외 비중"),
        ]
    ]
    coupon_type_df = pd.DataFrame(coupon_type_rows)
    coupon_type_df["적용 비중"] = coupon_type_df["적용 비중"].fillna(0)
    type_col1, type_col2 = st.columns([1.2, 1])
    with type_col1:
        st.dataframe(
            coupon_type_df.style.format({"적용건수": "{:,.0f}", "적용 비중": "{:.1f}%"}),
            use_container_width=True, hide_index=True, height=160,
        )
    with type_col2:
        fig_coupon_mix = go.Figure(go.Bar(
            x=coupon_type_df["쿠폰 유형"], y=coupon_type_df["적용건수"],
            marker_color=["#2F6FEC", "#EF4770", "#9340D1"],
            text=coupon_type_df["적용건수"].map(lambda count: f"{count:,.0f}"),
            textposition="outside",
            hovertemplate="%{x}: %{y:,.0f}건<extra></extra>",
        ))
        fig_coupon_mix.update_layout(
            height=195, margin=dict(l=4, r=4, t=18, b=15),
            showlegend=False, plot_bgcolor="white", paper_bgcolor="white",
            xaxis=dict(title=None), yaxis=dict(title=None, visible=False),
        )
        st.plotly_chart(fig_coupon_mix, use_container_width=True, config={"displayModeBar": False})
    st.caption("쿠폰 유형별 비중은 전체 쿠폰 적용건수(세 유형 합계) 대비 비중입니다.")

    st.markdown('<div class="subsection-title">상품별 상세</div>', unsafe_allow_html=True)
    period_options = ["선택 기간 전체"] + coupon_period_data["기간"].tolist()
    coupon_detail_period = st.selectbox(
        "조회 기간", period_options, index=0, key=f"coupon_product_period_{coupon_period}",
    )
    if coupon_detail_period == "선택 기간 전체":
        coupon_detail_work = coupon_work.copy()
    else:
        selected_key = coupon_period_data.loc[
            coupon_period_data["기간"] == coupon_detail_period, coupon_period_key,
        ].iloc[0]
        coupon_detail_work = coupon_work[
            coupon_work[coupon_period_key] == selected_key
        ].copy()

    product_coupon = _coupon_dashboard_aggregate(coupon_detail_work, ["_coupon_product_key"])
    latest_product_rows = (
        coupon_detail_work.sort_values("_date", kind="stable")
        .drop_duplicates("_coupon_product_key", keep="last")
    )
    product_info_columns = [
        column for column in ["_coupon_product_key", "알파코드", "쇼라코드", "상품명"]
        if column in latest_product_rows.columns
    ]
    product_coupon = product_coupon.merge(
        latest_product_rows[product_info_columns], on="_coupon_product_key", how="left",
    )
    product_coupon = product_coupon.sort_values("주문금액", ascending=False, kind="stable").reset_index(drop=True)
    coupon_product_view = _coupon_dashboard_display(
        product_coupon, ["알파코드", "쇼라코드", "상품명"], products=True,
    )
    st.caption(f"상품 {len(coupon_product_view):,}개 · 동일 알파코드/쇼라코드의 선택 기간 실적 합산 · 주문금액 높은 순")
    st.dataframe(
        _coupon_dashboard_style(coupon_product_view),
        use_container_width=True, hide_index=True,
        height=min(650, 45 + len(coupon_product_view) * 35),
    )

# ─────────────────────────────────────────────────────────────────────────────
# 실적 요인 분석
# ─────────────────────────────────────────────────────────────────────────────
elif menu == "실적요인분석":
    st.caption("🔗 현재 브라우저 주소를 그대로 공유하면 실적 요인 분석 화면으로 바로 연결됩니다.")
    st.markdown('<div class="section-title">실적 요인 분석</div>', unsafe_allow_html=True)
    st.caption(
        "선택한 주간·월간·직접 지정 기간을 비교 기간과 동일 조건으로 대조해 상승·하락 요인을 확인합니다. "
        "상품별 CTR은 제공되지 않아 상품은 주문금액·가격, CTR은 발송 회차·타겟·SEG 기준으로 분석합니다."
    )

    st.markdown(
        """
        <style>
          .factor-condition{border:1px solid #e3e7ed;border-radius:9px;background:#fff;
            padding:9px 11px;margin-bottom:7px;display:flex;justify-content:space-between;gap:8px}
          .factor-condition-name{font-size:13px;color:#64748b;font-weight:800}
          .factor-condition-value{font-size:13px;color:#111827;font-weight:900;text-align:right}
          .factor-mix-card{border:1px solid #dfe4ec;border-radius:11px;background:#fff;
            padding:13px 15px;min-height:224px;box-shadow:0 2px 8px rgba(25,42,70,.035)}
          .factor-mix-title{font-size:16px;font-weight:900;color:#111827;margin-bottom:10px}
          .factor-mix-grid{display:grid;grid-template-columns:minmax(94px,1fr) minmax(92px,1fr) minmax(92px,1fr);
            align-items:center;font-size:12px}
          .factor-mix-grid>div{padding:7px 5px;border-top:1px solid #edf0f4}
          .factor-mix-grid .factor-mix-head{border-top:0;color:#64748b;font-weight:850;padding-top:2px}
          .factor-mix-grid .factor-mix-period{text-align:right;color:#475569;font-weight:850;line-height:1.35}
          .factor-mix-grid .factor-mix-label{color:#475569;font-weight:750}
          .factor-mix-grid .factor-mix-value{text-align:right;color:#111827;font-weight:900;white-space:nowrap}
        </style>
        """,
        unsafe_allow_html=True,
    )

    control_1, control_2, control_3, control_4, control_5 = st.columns([0.8, 1.35, 1.15, 0.8, 1.0])
    with control_1:
        factor_unit = st.selectbox(
            "분석 단위", ["주간", "월간", "직접 기간"], key="factor_analysis_unit"
        )
    with control_4:
        factor_send_type = st.selectbox(
            "발송 유형", ["전체", "MMS", "RCS"], index=1,
            key=f"factor_send_type_{factor_unit}",
        )
    with control_5:
        factor_promotion_mode = st.selectbox(
            "프로모션", ["전체", "프로모션 제외", "프로모션만"], index=1,
            key=f"factor_promotion_{factor_unit}",
        )

    factor_date_values = pd.to_datetime(
        products.get("_date", pd.Series(dtype="datetime64[ns]")), errors="coerce"
    ).dropna()
    if factor_date_values.empty:
        st.info("실적 요인 분석에 사용할 발송일 데이터가 없습니다.")
        st.stop()
    factor_data_min = factor_date_values.min().normalize()
    factor_data_max = factor_date_values.max().normalize()

    if factor_unit == "직접 기간":
        factor_default_current_start = max(
            factor_data_min, factor_data_max - pd.Timedelta(days=6)
        )
        with control_2:
            factor_current_dates = st.date_input(
                "기준 기간",
                value=(factor_default_current_start.date(), factor_data_max.date()),
                min_value=factor_data_min.date(),
                max_value=factor_data_max.date(),
                key="factor_custom_current_range",
            )
        with control_3:
            factor_compare_mode = st.selectbox(
                "비교 기준", ["직전 동일 일수", "전년 동일 기간", "직접 지정"],
                key="factor_compare_mode_직접기간",
            )
        if not isinstance(factor_current_dates, (list, tuple)) or len(factor_current_dates) != 2:
            st.info("기준 기간의 시작일과 종료일을 모두 선택해주세요.")
            st.stop()
        factor_current_start = pd.Timestamp(factor_current_dates[0]).normalize()
        factor_current_end = pd.Timestamp(factor_current_dates[1]).normalize()
        factor_period_days = max((factor_current_end - factor_current_start).days + 1, 1)

        if factor_compare_mode == "직전 동일 일수":
            factor_compare_end = factor_current_start - pd.Timedelta(days=1)
            factor_compare_start = factor_compare_end - pd.Timedelta(days=factor_period_days - 1)
        elif factor_compare_mode == "전년 동일 기간":
            factor_compare_start = factor_current_start - pd.DateOffset(years=1)
            factor_compare_end = factor_current_end - pd.DateOffset(years=1)
        else:
            factor_direct_default_end = factor_current_start - pd.Timedelta(days=1)
            if factor_direct_default_end < factor_data_min:
                factor_direct_default_start = factor_data_min
                factor_direct_default_end = min(
                    factor_data_max,
                    factor_direct_default_start + pd.Timedelta(days=factor_period_days - 1),
                )
            else:
                factor_direct_default_start = max(
                    factor_data_min,
                    factor_direct_default_end - pd.Timedelta(days=factor_period_days - 1),
                )
            factor_compare_dates = st.date_input(
                "비교 기간",
                value=(factor_direct_default_start.date(), factor_direct_default_end.date()),
                min_value=factor_data_min.date(),
                max_value=factor_data_max.date(),
                key=(
                    "factor_custom_compare_range_"
                    f"{factor_current_start:%Y%m%d}_{factor_current_end:%Y%m%d}"
                ),
            )
            if not isinstance(factor_compare_dates, (list, tuple)) or len(factor_compare_dates) != 2:
                st.info("비교 기간의 시작일과 종료일을 모두 선택해주세요.")
                st.stop()
            factor_compare_start = pd.Timestamp(factor_compare_dates[0]).normalize()
            factor_compare_end = pd.Timestamp(factor_compare_dates[1]).normalize()

        # 직접 선택 기간과 같은 길이의 이전 5개 구간을 최근 추이에 사용합니다.
        factor_catalog, factor_current_index, factor_compare_index = _factor_custom_catalog(
            factor_current_start,
            factor_current_end,
            factor_compare_start,
            factor_compare_end,
        )
    else:
        factor_catalog = _factor_period_catalog(products, factor_unit)
        if len(factor_catalog) < 2:
            st.info("비교할 수 있는 기간 데이터가 2개 이상 필요합니다.")
            st.stop()

        factor_labels = [item["label"] for item in factor_catalog]
        with control_2:
            factor_current_label = st.selectbox(
                "기준 기간", factor_labels, index=len(factor_labels) - 1,
                key=f"factor_current_{factor_unit}",
            )
        factor_current_index = factor_labels.index(factor_current_label)
        with control_3:
            factor_compare_mode = st.selectbox(
                "비교 기준", ["직전 기간", "전년 동일 시즌", "직접 선택"],
                key=f"factor_compare_mode_{factor_unit}",
            )
        factor_default_compare = _factor_default_compare_index(
            factor_catalog, factor_current_index, factor_compare_mode
        )
        factor_compare_label = st.selectbox(
            "비교 기간",
            factor_labels,
            index=factor_default_compare,
            key=(
                f"factor_compare_period_{factor_unit}_{factor_current_index}_"
                f"{factor_compare_mode}"
            ),
            disabled=factor_compare_mode != "직접 선택",
        )
        factor_compare_index = factor_labels.index(factor_compare_label)

    factor_current_period = factor_catalog[factor_current_index]
    factor_compare_period = factor_catalog[factor_compare_index]
    if factor_compare_index == factor_current_index:
        st.warning("기준 기간과 비교 기간이 같습니다. 다른 비교 기간을 선택해주세요.")
        st.stop()
    factor_ranges_overlap = not (
        factor_compare_period["end"] < factor_current_period["start"]
        or factor_compare_period["start"] > factor_current_period["end"]
    )
    if factor_ranges_overlap:
        st.warning("기준 기간과 비교 기간이 일부 겹칩니다. 중복 일자의 실적이 양쪽에 함께 반영됩니다.")

    factor_signature = (
        factor_unit,
        factor_current_period["key"],
        factor_compare_period["key"],
        factor_send_type,
        factor_promotion_mode,
    )
    factor_bundle = _menu_cache_get(
        "performance_factor_analysis_v10_target_new",
        factor_signature,
        lambda: _build_factor_analysis_bundle(
            products, sends, messages, promotions,
            factor_catalog, factor_current_index, factor_compare_index,
            factor_send_type, factor_promotion_mode,
        ),
        max_entries=12,
    )
    factor_current = factor_bundle["current_metrics"]
    factor_previous = factor_bundle["previous_metrics"]

    if factor_current["발송횟수"] == 0 or factor_previous["발송횟수"] == 0:
        st.warning(
            "선택 조건에서 기준 기간 또는 비교 기간의 발송 데이터가 없습니다. "
            "발송 유형·프로모션 조건을 확인해주세요."
        )

    def _factor_change(cur, prev, pp=False):
        cur, prev = float(cur or 0), float(prev or 0)
        if pp:
            return cur - prev
        return (cur - prev) / abs(prev) if prev else None

    def _factor_delta_text(value, pp=False, money=False):
        if value is None or pd.isna(value):
            return "-"
        if pp:
            return f"{float(value) * 100:+.1f}%p"
        if money:
            return f"{float(value):+,.0f}원"
        return f"{float(value) * 100:+.1f}%"

    driver_table = factor_bundle.get("drivers", pd.DataFrame()).copy()
    # 코드 배포 직후 이전 세션 캐시가 남아 있어도 신규 표 구조로 즉시 재계산합니다.
    if driver_table.empty or "_score" not in driver_table.columns:
        driver_table = _factor_driver_table(factor_current, factor_previous)

    st.markdown('<div class="subsection-title">비교 조건</div>', unsafe_allow_html=True)
    send_delta = _factor_change(factor_current["발송건수"], factor_previous["발송건수"])
    factor_current_days = int(
        (factor_current_period["end"] - factor_current_period["start"]).days + 1
    )
    factor_compare_days = int(
        (factor_compare_period["end"] - factor_compare_period["start"]).days + 1
    )
    if factor_current["발송횟수"] == 0 or factor_previous["발송횟수"] == 0:
        factor_comparison_status = "주의 · 발송 데이터 없음"
    elif factor_current_days != factor_compare_days:
        factor_comparison_status = "주의 · 기간 일수 다름"
    elif factor_ranges_overlap:
        factor_comparison_status = "주의 · 기간 일부 겹침"
    elif min(factor_current["발송횟수"], factor_previous["발송횟수"]) * 2 < max(
        factor_current["발송횟수"], factor_previous["발송횟수"]
    ):
        factor_comparison_status = "확인 필요 · 발송횟수 차이 큼"
    else:
        factor_comparison_status = "양호"
    condition_items = [
        (
            "기준기간",
            f'{factor_current_period["start"]:%Y-%m-%d} ~ {factor_current_period["end"]:%Y-%m-%d}',
        ),
        (
            "비교기간",
            f'{factor_compare_period["start"]:%Y-%m-%d} ~ {factor_compare_period["end"]:%Y-%m-%d}',
        ),
        ("비교일수", f"{factor_compare_days}일 → {factor_current_days}일"),
        ("비교상태", factor_comparison_status),
        ("발송유형", factor_send_type),
        ("프로모션", factor_promotion_mode),
        ("발송횟수", f'{factor_previous["발송횟수"]:,}회 → {factor_current["발송횟수"]:,}회'),
        ("발송모수", _factor_delta_text(send_delta)),
        ("CTR 집계", "동일 원천 데이터 기준"),
    ]
    condition_columns = st.columns(3)
    for condition_index, (condition_name, condition_value) in enumerate(condition_items):
        with condition_columns[condition_index % 3]:
            st.markdown(
                '<div class="factor-condition">'
                f'<span class="factor-condition-name">{_html.escape(str(condition_name))}</span>'
                f'<span class="factor-condition-value">{_html.escape(str(condition_value))}</span>'
                '</div>',
                unsafe_allow_html=True,
            )

    st.markdown('<div class="subsection-title">주요 실적 요인</div>', unsafe_allow_html=True)
    driver_view = driver_table.drop(columns=["_score"], errors="ignore").copy()
    selectable_dataframe(
        driver_view,
        key=f"factor_drivers_{hashlib.sha1(repr(factor_signature).encode()).hexdigest()[:8]}",
        use_container_width=True,
        hide_index=True,
    )
    st.caption(
        f'상품 개수·비중의 분모는 상품 편성 행 수입니다 '
        f'· 비교 기간 {int(factor_previous.get("전체 상품수", 0) or 0):,}개 '
        f'· 기준 기간 {int(factor_current.get("전체 상품수", 0) or 0):,}개. '
        "최저가 미확보·100만원 미만 상품은 감소할수록 개선으로 판단합니다."
    )

    st.markdown('<div class="subsection-title">상품구성 · 성과구간</div>', unsafe_allow_html=True)
    current_operation = factor_bundle["current_operation_performance"].copy()
    compare_operation = factor_bundle["compare_operation_performance"].copy()
    current_operation_lookup = {
        str(row["구분"]): row for _, row in current_operation.iterrows()
    }
    compare_operation_lookup = {
        str(row["구분"]): row for _, row in compare_operation.iterrows()
    }

    def _factor_mix_count_text(row, count_column, share_column):
        count = int(row.get(count_column, 0) or 0)
        share = float(row.get(share_column, 0) or 0) * 100
        return f"{count:,}건 · {share:.1f}%"

    def _factor_mix_money_text(value):
        value = float(value or 0)
        if abs(value) >= 100_000_000:
            return f"{value / 100_000_000:.2f}억원"
        if abs(value) >= 10_000:
            return f"{value / 10_000:,.0f}만원"
        return f"{value:,.0f}원"

    empty_operation_row = {
        "전체": 0, "전체 비중": 0.0,
        "300만원 이상": 0, "300만원 이상 비중": 0.0,
        "100만원 미만": 0, "100만원 미만 비중": 0.0,
        "평균금액": 0.0,
    }
    operation_card_columns = st.columns(3)
    for operation_column, operation_name in zip(
        operation_card_columns, ["재편성", "유사신규 / 신규(타겟)", "신규"]
    ):
        current_row = current_operation_lookup.get(operation_name, empty_operation_row)
        compare_row = compare_operation_lookup.get(operation_name, empty_operation_row)
        card_rows = [
            ("전체 구성", _factor_mix_count_text(compare_row, "전체", "전체 비중"), _factor_mix_count_text(current_row, "전체", "전체 비중")),
            ("300만원 이상", _factor_mix_count_text(compare_row, "300만원 이상", "300만원 이상 비중"), _factor_mix_count_text(current_row, "300만원 이상", "300만원 이상 비중")),
            ("100만원 미만", _factor_mix_count_text(compare_row, "100만원 미만", "100만원 미만 비중"), _factor_mix_count_text(current_row, "100만원 미만", "100만원 미만 비중")),
            ("상품당 주문금액", _factor_mix_money_text(compare_row.get("평균금액", 0)), _factor_mix_money_text(current_row.get("평균금액", 0))),
        ]
        card_cells = [
            '<div class="factor-mix-head">성과구간</div>',
            '<div class="factor-mix-head factor-mix-period">'
            f'비교기간<br>{factor_compare_period["start"]:%m.%d}~{factor_compare_period["end"]:%m.%d}</div>',
            '<div class="factor-mix-head factor-mix-period">'
            f'기준기간<br>{factor_current_period["start"]:%m.%d}~{factor_current_period["end"]:%m.%d}</div>',
        ]
        for row_label, compare_text, current_text in card_rows:
            card_cells.extend([
                f'<div class="factor-mix-label">{row_label}</div>',
                f'<div class="factor-mix-value">{compare_text}</div>',
                f'<div class="factor-mix-value">{current_text}</div>',
            ])
        with operation_column:
            st.markdown(
                '<div class="factor-mix-card">'
                f'<div class="factor-mix-title">{operation_name}</div>'
                f'<div class="factor-mix-grid">{"".join(card_cells)}</div>'
                '</div>',
                unsafe_allow_html=True,
            )

    (
        factor_current_product_tab,
        factor_compare_product_tab,
        factor_mix_tab,
        factor_target_tab,
        factor_material_tab,
        factor_operation_tab,
        factor_trend_tab,
    ) = st.tabs([
        "기준기간상품", "비교기간상품", "상품구성", "타겟성과",
        "소재문구", "운영조건", "최근추이",
    ])
    factor_key = hashlib.sha1(repr(factor_signature).encode()).hexdigest()[:10]

    def _factor_product_change_styles(data: pd.DataFrame) -> pd.DataFrame:
        styles = pd.DataFrame(
            "color: #111827;",
            index=data.index,
            columns=data.columns,
        )
        for column in ["평균 대비", "최고 대비", "평균가 대비", "최고실적가 대비"]:
            if column not in data.columns:
                continue
            values = pd.to_numeric(data[column], errors="coerce")
            styles.loc[values.gt(0), column] = "color: #d64545; font-weight: 600;"
            styles.loc[values.lt(0), column] = "color: #2f6fec; font-weight: 600;"
        for column in ["실적 구분", "평균가 구분", "최고실적가 구분"]:
            if column not in data.columns:
                continue
            values = data[column].fillna("").astype(str).str.strip()
            styles.loc[values.eq("상승"), column] = "color: #d64545; font-weight: 600;"
            styles.loc[values.eq("하락"), column] = "color: #2f6fec; font-weight: 600;"
        return styles

    def _render_factor_product_period(tab, bundle_key, period, table_key):
        with tab:
            st.caption(
                f'{period["start"]:%Y-%m-%d} ~ {period["end"]:%Y-%m-%d} · '
                "상품별 실제 발송 회차를 각각 표시 · 같은 날짜·시간대의 V1/V2는 합산해 1회 처리 · "
                "이전 평균·최고실적은 해당 회차 이전 발송 이력 기준 · "
                "실적 구분은 이전 평균실적 대비 ±10% 이내 유지 · "
                "판매가 구분은 이전 평균·최고실적 당시 판매가 대비 각각 ±2% 이내 유지 · "
                "숫자 열은 전체 수치 기준으로 정렬"
            )
            view = factor_bundle[bundle_key].copy()
            if view.empty:
                st.info("해당 기간에 표시할 발송 상품이 없습니다.")
                return
            view = clean_identifier_columns(view)
            number_formats = {
                column: "{:,.0f}"
                for column in [
                    "누적 MMS 발송횟수", "회차 실적", "이전 평균실적",
                    "이전 최고실적", "회차 판매가", "이전 평균 판매가",
                    "최고실적 당시 판매가",
                ]
                if column in view.columns
            }
            number_formats.update({
                column: "{:+.1f}%"
                for column in ["평균 대비", "최고 대비", "평균가 대비", "최고실적가 대비"]
                if column in view.columns
            })
            styled_view = (
                view.style
                .format(number_formats, na_rep="-")
                .apply(_factor_product_change_styles, axis=None)
            )
            selectable_dataframe(
                styled_view,
                key=f"factor_products_{table_key}_{factor_key}",
                use_container_width=True,
                hide_index=True,
                height=min(760, 42 + len(view) * 35),
            )

    _render_factor_product_period(
        factor_current_product_tab,
        "current_product_analysis",
        factor_current_period,
        "current",
    )
    _render_factor_product_period(
        factor_compare_product_tab,
        "compare_product_analysis",
        factor_compare_period,
        "compare",
    )

    with factor_mix_tab:
        factor_mix_view = factor_bundle["composition"].copy()
        factor_mix_view["개수 증감"] = factor_mix_view["개수 증감"].map(lambda value: f"{int(value):+d}개")
        factor_mix_view["비중 증감(%p)"] = factor_mix_view["비중 증감(%p)"].map(
            lambda value: "-" if pd.isna(value) else f"{float(value):+.1f}%p"
        )
        selectable_dataframe(
            factor_mix_view, key=f"factor_mix_{factor_key}",
            use_container_width=True, hide_index=True,
        )
        current_mix_products = factor_bundle["current_products"].copy()
        current_mix_labels = _weekly_normalize_operation_labels(current_mix_products)
        if current_mix_labels is not None:
            current_mix_labels = current_mix_labels.reindex(current_mix_products.index).fillna("").astype(str)
            rerun_mask = current_mix_labels.str.contains("재편성", na=False)
            similar_mask = _operation_similar_target_mask(current_mix_labels) & ~rerun_mask
            for label, mask in [
                ("유사신규 / 신규(타겟) 상품", similar_mask),
                ("신규 상품", current_mix_labels.str.contains("신규", na=False) & ~similar_mask & ~rerun_mask),
            ]:
                with st.expander(f"▶ {label}", expanded=False):
                    item_rows = current_mix_products.loc[mask].copy()
                    item_cols = [c for c in ["알파코드", "쇼라코드", "상품명", "멤버십혜택가", "주문금액"] if c in item_rows.columns]
                    if item_rows.empty:
                        st.caption(f"선택 기간의 {label}이 없습니다.")
                    else:
                        item_view = item_rows[item_cols].copy()
                        for col in ["멤버십혜택가", "주문금액"]:
                            if col in item_view.columns:
                                item_view[col] = item_view[col].map(format_integer_price)
                        selectable_dataframe(
                            clean_identifier_columns(item_view),
                            key=f"factor_mix_items_{label}_{factor_key}",
                            use_container_width=True, hide_index=True,
                        )

    with factor_target_tab:
        target_view = factor_bundle["targets"].copy()
        if target_view.empty:
            st.info("타겟별 비교 데이터가 없습니다.")
        else:
            target_view["타겟"] = (
                target_view["_fa_gender"].astype(str) + " " + target_view["_fa_age"].astype(str)
            ).str.strip()
            target_view = target_view[[
                "타겟", "현재_발송건수", "현재_CTR", "CTR_증감",
                "현재_SPM", "SPM_증감", "현재_주문금액", "주문금액_증감",
            ]].rename(columns={
                "현재_발송건수": "발송건수", "현재_CTR": "CTR", "CTR_증감": "CTR 증감",
                "현재_SPM": "SPM", "SPM_증감": "SPM 증감", "현재_주문금액": "주문금액",
                "주문금액_증감": "주문금액 증감",
            })
            target_view["발송건수"] = target_view["발송건수"].map(lambda v: f"{float(v):,.0f}")
            target_view["CTR"] = target_view["CTR"].map(lambda v: f"{float(v) * 100:.1f}%")
            target_view["CTR 증감"] = target_view["CTR 증감"].map(lambda v: f"{float(v) * 100:+.1f}%p")
            target_view["SPM"] = target_view["SPM"].map(lambda v: f"{float(v):.1f}")
            target_view["SPM 증감"] = target_view["SPM 증감"].map(lambda v: f"{float(v):+.1f}")
            for col in ["주문금액", "주문금액 증감"]:
                target_view[col] = target_view[col].map(lambda v: f"{float(v):+,.0f}원" if col.endswith("증감") else f"{float(v):,.0f}원")
            selectable_dataframe(target_view, key=f"factor_target_{factor_key}", use_container_width=True, hide_index=True)

    with factor_material_tab:
        st.caption("소재·문구는 발송 회차 기준이며 상품별 CTR을 의미하지 않습니다.")
        material_view = factor_bundle["materials"].copy()
        if material_view.empty:
            st.info("소재·문구 비교 데이터가 없습니다.")
        else:
            material_view["CTR"] = material_view["CTR"].map(lambda v: f"{float(v) * 100:.1f}%")
            material_view["CTR 증감(%p)"] = material_view["CTR 증감(%p)"].map(lambda v: f"{float(v):+.1f}%p")
            material_view["SPM"] = material_view["SPM"].map(lambda v: f"{float(v):.1f}")
            material_view["SPM 증감(원)"] = material_view["SPM 증감(원)"].map(lambda v: f"{float(v):+.1f}")
            material_view["주문금액"] = material_view["주문금액"].map(lambda v: f"{float(v):,.0f}원")
            selectable_dataframe(material_view, key=f"factor_material_{factor_key}", use_container_width=True, hide_index=True, height=620)

    with factor_operation_tab:
        operation_view = factor_bundle["operations"].copy()
        if operation_view.empty:
            st.info("운영 조건 비교 데이터가 없습니다.")
        else:
            operation_view["CTR"] = operation_view["CTR"].map(lambda v: "-" if pd.isna(v) else f"{float(v) * 100:.1f}%")
            operation_view["CTR 증감(%p)"] = operation_view["CTR 증감(%p)"].map(lambda v: "-" if pd.isna(v) else f"{float(v):+.1f}%p")
            operation_view["SPM"] = operation_view["SPM"].map(lambda v: "-" if pd.isna(v) else f"{float(v):.1f}")
            operation_view["SPM 증감(원)"] = operation_view["SPM 증감(원)"].map(lambda v: "-" if pd.isna(v) else f"{float(v):+.1f}")
            operation_view["주문금액 증감"] = operation_view["주문금액 증감"].map(lambda v: f"{float(v):+,.0f}원")
            selectable_dataframe(operation_view, key=f"factor_operation_{factor_key}", use_container_width=True, hide_index=True)

    with factor_trend_tab:
        trend_view = factor_bundle["trend"].copy()
        if trend_view.empty:
            st.info("최근 추이 데이터가 없습니다.")
        else:
            trend_ctr_fig = go.Figure()
            trend_ctr_fig.add_trace(go.Scatter(
                x=trend_view["기간"], y=trend_view["CTR"] * 100,
                mode="lines+markers+text", text=trend_view["CTR"].map(lambda v: f"{v * 100:.1f}%"),
                textposition="top center", name="CTR",
            ))
            trend_ctr_fig.update_layout(title="최근 CTR 추이", height=350, margin=dict(l=35, r=20, t=55, b=75), showlegend=False)
            trend_ctr_fig.update_yaxes(ticksuffix="%")
            trend_spm_fig = go.Figure()
            trend_spm_fig.add_trace(go.Scatter(
                x=trend_view["기간"], y=trend_view["SPM"],
                mode="lines+markers+text", text=trend_view["SPM"].map(lambda v: f"{v:.1f}"),
                textposition="top center", name="SPM",
            ))
            trend_spm_fig.update_layout(title="최근 SPM 추이", height=350, margin=dict(l=35, r=20, t=55, b=75), showlegend=False)
            trend_left, trend_right = st.columns(2)
            with trend_left:
                st.plotly_chart(trend_ctr_fig, use_container_width=True, config={"displayModeBar": False})
            with trend_right:
                st.plotly_chart(trend_spm_fig, use_container_width=True, config={"displayModeBar": False})
            trend_display = trend_view.copy()
            trend_display["주문금액"] = trend_display["주문금액"].map(lambda v: f"{float(v):,.0f}원")
            trend_display["CTR"] = trend_display["CTR"].map(lambda v: f"{float(v) * 100:.1f}%")
            trend_display["SPM"] = trend_display["SPM"].map(lambda v: f"{float(v):.1f}")
            selectable_dataframe(trend_display, key=f"factor_trend_{factor_key}", use_container_width=True, hide_index=True)


# ─────────────────────────────────────────────────────────────────────────────
# 상품구분
# ─────────────────────────────────────────────────────────────────────────────
elif menu == "상품구분":
    st.markdown('<div class="section-title">상품별 성과</div>', unsafe_allow_html=True)
    st.caption("🔗 현재 브라우저 주소를 그대로 공유하면 상품별 성과 화면으로 바로 연결됩니다.")

    st.markdown('<div class="subsection-title">상품 등급 기준</div>', unsafe_allow_html=True)
    st.caption("상품별 주문금액 기준")
    grade_rule_df = pd.DataFrame({
        "주문금액": [
            "100만원 미만",
            "100만원 이상 ~ 200만원 미만",
            "200만원 이상 ~ 300만원 미만",
            "300만원 이상 ~ 500만원 미만",
            "500만원 이상",
        ],
        "등급": ["🔴 부진 상품", "🟠 관찰 상품", "🟡 안정 상품", "🟢 우수 상품", "🔵 핵심 상품"],
    })
    st.dataframe(grade_rule_df, use_container_width=True, hide_index=True, height=212)

    filter_col1, filter_col2 = st.columns([1.5, 1])
    with filter_col1:
        date_range = st.date_input(
            "조회 기간",
            [products["_date"].min().date(), products["_date"].max().date()],
            key="product_group_date_range",
        )
    with filter_col2:
        grade_filter = st.multiselect(
            "상품등급 선택",
            GRADE_ORDER,
            default=GRADE_ORDER,
            key="product_group_grade_filter",
        )

    if len(date_range) == 2:
        start, end = date_range
    else:
        start = products["_date"].min().date()
        end = products["_date"].max().date()

    search_col1, search_col2 = st.columns(2)
    with search_col1:
        product_number_search = st.text_input(
            "상품번호 검색",
            placeholder="쇼라코드 또는 알파코드",
            key="product_group_number_search",
        )
    with search_col2:
        product_name_search = st.text_input(
            "상품명 검색",
            placeholder="상품명 일부 입력",
            key="product_group_name_search",
        )

    # 동일 상품번호 통합·등급·최근실적 계산은 조회 기간별로 캐시해
    # 행 선택 등 단순 상호작용에서 전체 재계산하지 않는다.
    product_code_keys = [c for c in ["쇼라코드", "알파코드"] if c in products.columns]
    group_keys = product_code_keys if product_code_keys else ["상품명"]
    product_data_version = st.session_state.get("data_version")
    if not product_data_version:
        product_data_version = f"session:{id(products)}:{len(products)}"

    grouped = _build_product_group_summary_cached(
        products,
        start,
        end,
        str(product_data_version),
    )

    kpi_cols = st.columns(6)
    kpi_values = [
        ("상품수", len(grouped)),
        ("🔵 핵심", int((grouped["등급"] == "핵심 상품").sum())),
        ("🟢 우수", int((grouped["등급"] == "우수 상품").sum())),
        ("🟡 안정", int((grouped["등급"] == "안정 상품").sum())),
        ("🟠 관찰", int((grouped["등급"] == "관찰 상품").sum())),
        ("🔴 부진", int((grouped["등급"] == "부진 상품").sum())),
    ]
    for col, (label, value) in zip(kpi_cols, kpi_values):
        with col:
            st.metric(label, f"{value:,}개")

    result = grouped[grouped["등급"].isin(grade_filter)].copy()

    if product_number_search.strip():
        # 쉼표·줄바꿈·공백 등으로 여러 상품번호를 입력할 수 있도록 분리
        number_queries = [
            query.strip()
            for query in re.split(r"[,;|\s]+", product_number_search.strip())
            if query.strip()
        ]
        number_mask = pd.Series(False, index=result.index)
        for code_col in ["쇼라코드", "알파코드"]:
            if code_col in result.columns:
                code_values = result[code_col].astype(str)
                for number_query in number_queries:
                    number_mask |= code_values.str.contains(
                        number_query, case=False, na=False, regex=False
                    )
        result = result[number_mask]

    if product_name_search.strip():
        # 대표 상품명뿐 아니라 동일 상품번호의 과거 상품명 전체를 대상으로 검색
        product_name_search_col = "상품명검색" if "상품명검색" in result.columns else "상품명"
        result = result[result[product_name_search_col].astype(str).str.contains(
            product_name_search.strip(), case=False, na=False, regex=False
        )]

    display_cols = [
        c for c in [
            "쇼라코드", "알파코드", "상품명", "운영횟수",
            "최고실적", "최저실적", "평균실적", "최근실적", "평균 대비", "등급",
        ] if c in result.columns
    ]
    display_df = result[display_cols].copy().reset_index(drop=True)

    for money_col in ["최고실적", "최저실적", "평균실적", "최근실적"]:
        if money_col in display_df.columns:
            display_df[money_col] = display_df[money_col].map(format_integer_price)

    if "평균 대비" in display_df.columns:
        display_df["평균 대비"] = display_df["평균 대비"].map(
            lambda value: "-" if pd.isna(value) else f"{float(value):+.1f}%"
        )

    st.caption(f"조회 상품 {len(display_df):,}개 · 행을 선택하면 아래에 발송 이력이 표시됩니다.")

    # 검색·필터 조건이 바뀌면 이전 행 선택값이 남지 않도록 표 key를 갱신
    selection_signature_text = "|".join([
        str(date_range),
        ",".join(map(str, grade_filter)),
        product_number_search.strip(),
        product_name_search.strip(),
        str(len(display_df)),
    ])
    selection_signature = sum(
        (idx + 1) * ord(char)
        for idx, char in enumerate(selection_signature_text)
    ) % 10_000_000_000

    selection_event = selectable_dataframe(
        display_df,
        key=f"product_group_summary_table_{selection_signature}",
        allow_row_selection=True,
        use_container_width=True,
        hide_index=True,
        height=500,
    )

    selected_rows = getattr(getattr(selection_event, "selection", None), "rows", [])
    result_reset = result.reset_index(drop=True)

    if selected_rows:
        selected_pos = int(selected_rows[0])
        if 0 <= selected_pos < len(result_reset):
            selected_record = result_reset.iloc[selected_pos]
        else:
            # 필터 변경 직후 남아 있는 오래된 선택 위치는 무시
            selected_record = None

        if selected_record is not None:

            selected_values = tuple(selected_record.get(key) for key in group_keys)
            history_view = _menu_cache_get(
                "product_selected_history",
                (tuple(group_keys), tuple(str(v) for v in selected_values)),
                lambda: _build_product_history_view_fast(products, group_keys, selected_values),
                max_entries=20,
            ).copy()

            st.markdown(
                f'<div class="subsection-title">발송 이력 · {selected_record.get("상품명", "")}</div>',
                unsafe_allow_html=True,
            )

            selectable_dataframe(
                history_view,
                key=f"product_group_history_{selection_signature}_{selected_pos}",
                use_container_width=True,
                hide_index=True,
                height=min(420, 42 + len(history_view) * 35),
            )




elif menu == "타겟별베스트상품":
    st.caption("🔗 현재 브라우저 주소를 그대로 공유하면 타겟별 베스트 화면으로 바로 연결됩니다.")
    st.markdown('<div class="section-title">타겟별 베스트</div>', unsafe_allow_html=True)
    st.caption("선택 기간의 실제 발송 상품을 남성3040 / 남성5060 / 여성3040 / 여성5060별로 구분해 주문금액 높은 순으로 보여줍니다.")

    product_dates = pd.to_datetime(products.get("_date"), errors="coerce").dropna()
    if product_dates.empty:
        st.info("상품 데이터에 조회 가능한 발송일이 없습니다.")
    else:
        target_best_min = product_dates.min().date()
        target_best_max = product_dates.max().date()

        default_draft, default_applied = _home_analysis_default_state(
            target_best_min, target_best_max
        )
        if "target_best_analysis_draft" not in st.session_state:
            st.session_state.target_best_analysis_draft = default_draft
        if "target_best_analysis_applied" not in st.session_state:
            st.session_state.target_best_analysis_applied = default_applied

        target_best_draft = st.session_state.target_best_analysis_draft
        target_best_applied = st.session_state.target_best_analysis_applied

        def _target_best_clamp_date(value, fallback):
            parsed = pd.to_datetime(value, errors="coerce")
            if pd.isna(parsed):
                return fallback
            return min(max(parsed.date(), target_best_min), target_best_max)

        for target_best_state in (target_best_draft, target_best_applied):
            target_best_state.setdefault("mode", "전체")
            target_best_state.setdefault("send_type", "전체")
            target_best_state["base_start"] = _target_best_clamp_date(
                target_best_state.get("base_start"), target_best_min
            )
            target_best_state["base_end"] = _target_best_clamp_date(
                target_best_state.get("base_end"), target_best_max
            )
            target_best_state.setdefault(
                "include_ranges",
                [{"id": 1, "start": target_best_min, "end": target_best_max}],
            )
            target_best_state.setdefault(
                "exclude_ranges",
                [{
                    "id": 1,
                    "start": target_best_min,
                    "end": target_best_min,
                    "reason_type": "사유 없음",
                    "reason_detail": "",
                    "reason": "",
                }],
            )
            target_best_state.setdefault("next_include_id", 2)
            target_best_state.setdefault("next_exclude_id", 2)
            for item in target_best_state["include_ranges"]:
                item["start"] = _target_best_clamp_date(item.get("start"), target_best_min)
                item["end"] = _target_best_clamp_date(item.get("end"), target_best_max)
            for item in target_best_state["exclude_ranges"]:
                item["start"] = _target_best_clamp_date(item.get("start"), target_best_min)
                item["end"] = _target_best_clamp_date(item.get("end"), target_best_min)
                item.setdefault("reason_type", "사유 없음")
                item.setdefault("reason_detail", "")
                item.setdefault("reason", "")

        st.markdown('<div class="subsection-title">조회 기간</div>', unsafe_allow_html=True)
        target_best_notice = st.session_state.pop("target_best_analysis_notice", None)
        if target_best_notice:
            st.success(target_best_notice)

        target_best_is_custom = (
            target_best_applied.get("mode", "전체") != "전체"
            or target_best_applied.get("send_type", "전체") != "전체"
            or target_best_applied.get("base_start") != target_best_min
            or target_best_applied.get("base_end") != target_best_max
        )
        if target_best_is_custom:
            target_best_parts = [str(target_best_applied.get("mode", "전체"))]
            target_best_parts.append(
                f"발송 유형 {target_best_applied.get('send_type', '전체')}"
            )
            target_best_parts.append(
                f"{pd.Timestamp(target_best_applied['base_start']):%Y-%m-%d}"
                f"~{pd.Timestamp(target_best_applied['base_end']):%Y-%m-%d}"
            )
            st.markdown(
                "<div style='display:inline-block;padding:5px 10px;margin-bottom:8px;"
                "border:1px solid #cfe0ff;border-radius:999px;background:#eef4ff;"
                "font-size:0.86rem;color:#2f6fec;font-weight:700;'>"
                f"📊 분석 조건 적용 중 · {' / '.join(target_best_parts)}</div>",
                unsafe_allow_html=True,
            )

        target_best_modes = ["전체", "포함구간", "제외구간", "포함 + 제외"]
        target_best_mode = str(target_best_draft.get("mode", "전체"))
        if target_best_mode not in target_best_modes:
            target_best_mode = "전체"
        target_best_send_types = ["전체", "MMS", "RCS"]
        target_best_send_type = str(target_best_draft.get("send_type", "전체"))
        if target_best_send_type not in target_best_send_types:
            target_best_send_type = "전체"

        target_mode_col, target_type_col, target_basis_col = st.columns(
            [1.55, 0.9, 1.12], gap="large"
        )
        with target_mode_col:
            target_best_draft["mode"] = st.radio(
                "📌 분석 방식",
                target_best_modes,
                index=target_best_modes.index(target_best_mode),
                horizontal=True,
                key="target_best_analysis_mode",
            )
        with target_type_col:
            target_best_draft["send_type"] = st.radio(
                "📨 발송 유형",
                target_best_send_types,
                index=target_best_send_types.index(target_best_send_type),
                horizontal=True,
                key="target_best_analysis_send_type",
            )
        with target_basis_col:
            target_best_basis = st.radio(
                "📦 집계 기준",
                ["발송일 기준", "상품 기준"],
                index=1 if st.session_state.get("target_best_integrated_analysis", False) else 0,
                horizontal=True,
                key="target_best_product_basis",
                help="발송일 기준은 기존 상품 행을 그대로 표시하고, 상품 기준은 알파코드·쇼라코드별로 선택 기간의 주문 실적을 합산합니다.",
            )
            target_best_integrated = target_best_basis == "상품 기준"

        st.markdown("**📅 조회 기간**")
        target_start_col, target_sep_col, target_end_col = st.columns([1, 0.08, 1])
        with target_start_col:
            target_best_draft["base_start"] = st.date_input(
                "기본 시작일",
                value=target_best_draft["base_start"],
                min_value=target_best_min,
                max_value=target_best_max,
                format="YYYY-MM-DD",
                key="target_best_analysis_base_start",
                label_visibility="collapsed",
            )
        with target_sep_col:
            st.markdown(
                "<div style='text-align:center;padding-top:8px;'>~</div>",
                unsafe_allow_html=True,
            )
        with target_end_col:
            target_best_draft["base_end"] = st.date_input(
                "기본 종료일",
                value=target_best_draft["base_end"],
                min_value=target_best_min,
                max_value=target_best_max,
                format="YYYY-MM-DD",
                key="target_best_analysis_base_end",
                label_visibility="collapsed",
            )

        target_best_base_invalid = (
            target_best_draft["base_start"] > target_best_draft["base_end"]
        )
        if target_best_base_invalid:
            st.warning("기본 기간의 시작일은 종료일보다 늦을 수 없습니다.")

        target_best_include_ranges = target_best_draft["include_ranges"]
        target_best_exclude_ranges = target_best_draft["exclude_ranges"]

        if target_best_draft["mode"] in {"포함구간", "포함 + 제외"}:
            include_summary = _home_analysis_range_summary(target_best_include_ranges)
            with st.expander(
                f"📂 포함구간 ({len(target_best_include_ranges)}) · {include_summary}",
                expanded=False,
            ):
                delete_include_id = None
                for idx, item in enumerate(target_best_include_ranges, start=1):
                    row = st.columns([0.14, 1, 0.08, 1, 0.34])
                    row[0].markdown(f"**{idx}**")
                    item["start"] = row[1].date_input(
                        f"포함 시작일 {idx}",
                        value=item["start"],
                        min_value=target_best_min,
                        max_value=target_best_max,
                        format="YYYY-MM-DD",
                        key=f"target_best_inc_start_{item['id']}",
                        label_visibility="collapsed",
                    )
                    row[2].markdown(
                        "<div style='text-align:center;padding-top:8px;'>~</div>",
                        unsafe_allow_html=True,
                    )
                    item["end"] = row[3].date_input(
                        f"포함 종료일 {idx}",
                        value=item["end"],
                        min_value=target_best_min,
                        max_value=target_best_max,
                        format="YYYY-MM-DD",
                        key=f"target_best_inc_end_{item['id']}",
                        label_visibility="collapsed",
                    )
                    if row[4].button(
                        "삭제",
                        key=f"target_best_inc_del_{item['id']}",
                        use_container_width=True,
                        disabled=len(target_best_include_ranges) <= 1,
                    ):
                        delete_include_id = item["id"]
                if delete_include_id is not None:
                    target_best_draft["include_ranges"] = [
                        item for item in target_best_include_ranges
                        if item["id"] != delete_include_id
                    ]
                    st.rerun()
                if st.button(
                    "＋ 포함구간 추가",
                    key="target_best_inc_add",
                    use_container_width=True,
                ):
                    new_id = target_best_draft["next_include_id"]
                    target_best_draft["next_include_id"] += 1
                    target_best_draft["include_ranges"].append({
                        "id": new_id,
                        "start": target_best_draft["base_start"],
                        "end": target_best_draft["base_start"],
                    })
                    st.rerun()
                valid_count, invalid_count = _home_analysis_valid_range_count(
                    target_best_draft["include_ranges"]
                )
                if valid_count == 0:
                    st.warning("적용 가능한 포함구간이 없습니다.")
                if invalid_count:
                    st.warning(
                        f"시작일이 종료일보다 늦은 포함구간 {invalid_count}개는 적용에서 제외됩니다."
                    )

        if target_best_draft["mode"] in {"제외구간", "포함 + 제외"}:
            exclude_summary = _home_analysis_range_summary(
                target_best_exclude_ranges, include_reason=True
            )
            target_best_reason_options = [
                "사유 없음", "보답프로그램", "기획전", "AI TEST",
                "시즌 제외", "데이터 이상", "기타",
            ]
            with st.expander(
                f"📂 제외구간 ({len(target_best_exclude_ranges)}) · {exclude_summary}",
                expanded=False,
            ):
                delete_exclude_id = None
                for idx, item in enumerate(target_best_exclude_ranges, start=1):
                    row = st.columns([0.12, 0.84, 0.06, 0.84, 0.92, 0.92, 0.3])
                    row[0].markdown(f"**{idx}**")
                    item["start"] = row[1].date_input(
                        f"제외 시작일 {idx}",
                        value=item["start"],
                        min_value=target_best_min,
                        max_value=target_best_max,
                        format="YYYY-MM-DD",
                        key=f"target_best_exc_start_{item['id']}",
                        label_visibility="collapsed",
                    )
                    row[2].markdown(
                        "<div style='text-align:center;padding-top:8px;'>~</div>",
                        unsafe_allow_html=True,
                    )
                    item["end"] = row[3].date_input(
                        f"제외 종료일 {idx}",
                        value=item["end"],
                        min_value=target_best_min,
                        max_value=target_best_max,
                        format="YYYY-MM-DD",
                        key=f"target_best_exc_end_{item['id']}",
                        label_visibility="collapsed",
                    )
                    reason_type = str(item.get("reason_type", "사유 없음"))
                    if reason_type not in target_best_reason_options:
                        reason_type = "기타" if item.get("reason") else "사유 없음"
                    item["reason_type"] = row[4].selectbox(
                        f"제외 사유 {idx}",
                        target_best_reason_options,
                        index=target_best_reason_options.index(reason_type),
                        key=f"target_best_exc_reason_type_{item['id']}",
                        label_visibility="collapsed",
                    )
                    if item["reason_type"] == "기타":
                        item["reason_detail"] = row[5].text_input(
                            f"기타 사유 {idx}",
                            value=item.get("reason_detail", ""),
                            placeholder="직접 입력",
                            key=f"target_best_exc_reason_detail_{item['id']}",
                            label_visibility="collapsed",
                        )
                        item["reason"] = item["reason_detail"].strip()
                    else:
                        row[5].markdown("<div style='height:38px;'></div>", unsafe_allow_html=True)
                        item["reason"] = (
                            "" if item["reason_type"] == "사유 없음"
                            else item["reason_type"]
                        )
                    if row[6].button(
                        "삭제",
                        key=f"target_best_exc_del_{item['id']}",
                        use_container_width=True,
                        disabled=len(target_best_exclude_ranges) <= 1,
                    ):
                        delete_exclude_id = item["id"]
                if delete_exclude_id is not None:
                    target_best_draft["exclude_ranges"] = [
                        item for item in target_best_exclude_ranges
                        if item["id"] != delete_exclude_id
                    ]
                    st.rerun()
                if st.button(
                    "＋ 제외구간 추가",
                    key="target_best_exc_add",
                    use_container_width=True,
                ):
                    new_id = target_best_draft["next_exclude_id"]
                    target_best_draft["next_exclude_id"] += 1
                    target_best_draft["exclude_ranges"].append({
                        "id": new_id,
                        "start": target_best_draft["base_start"],
                        "end": target_best_draft["base_start"],
                        "reason_type": "사유 없음",
                        "reason_detail": "",
                        "reason": "",
                    })
                    st.rerun()
                _, invalid_count = _home_analysis_valid_range_count(
                    target_best_draft["exclude_ranges"]
                )
                if invalid_count:
                    st.warning(
                        f"시작일이 종료일보다 늦은 제외구간 {invalid_count}개는 적용에서 제외됩니다."
                    )

        if target_best_base_invalid:
            target_best_preview = products.iloc[0:0].copy()
            target_best_base_preview = products.iloc[0:0].copy()
        else:
            target_best_base_preview = apply_home_analysis_date_filter(
                products,
                "전체",
                target_best_draft["base_start"],
                target_best_draft["base_end"],
                [],
                [],
            )
            target_best_preview = apply_home_analysis_date_filter(
                products,
                target_best_draft["mode"],
                target_best_draft["base_start"],
                target_best_draft["base_end"],
                target_best_draft["include_ranges"],
                target_best_draft["exclude_ranges"],
            )
            target_best_base_preview = apply_home_send_type_filter(
                target_best_base_preview, target_best_draft["send_type"]
            )
            target_best_preview = apply_home_send_type_filter(
                target_best_preview, target_best_draft["send_type"]
            )

        base_product_days = (
            int(pd.to_datetime(target_best_base_preview["_date"], errors="coerce").dt.normalize().nunique())
            if not target_best_base_preview.empty else 0
        )
        preview_product_days = (
            int(pd.to_datetime(target_best_preview["_date"], errors="coerce").dt.normalize().nunique())
            if not target_best_preview.empty else 0
        )
        preview_product_count = int(len(target_best_preview))

        result_col, apply_col, reset_col = st.columns([3.2, 0.9, 0.9])
        result_col.markdown(
            f"**📋 분석 대상 : {target_best_draft['send_type']} · "
            f"{preview_product_days:,}일 (상품 {preview_product_count:,}건) · "
            f"기본 {base_product_days:,}일 → 적용 {preview_product_days:,}일**"
        )
        apply_clicked = apply_col.button(
            "✔ 적용",
            key="target_best_analysis_apply",
            use_container_width=True,
            disabled=target_best_base_invalid or preview_product_count == 0,
        )
        reset_clicked = reset_col.button(
            "↺ 초기화",
            key="target_best_analysis_reset",
            use_container_width=True,
        )

        if preview_product_count == 0 and not target_best_base_invalid:
            st.warning("현재 조건에 해당하는 상품 데이터가 없어 적용할 수 없습니다.")

        if reset_clicked:
            reset_draft, reset_applied = _home_analysis_default_state(
                target_best_min, target_best_max
            )
            st.session_state.target_best_analysis_draft = reset_draft
            st.session_state.target_best_analysis_applied = reset_applied
            widget_keys = [
                key for key in list(st.session_state.keys())
                if key in {
                    "target_best_analysis_mode",
                    "target_best_analysis_send_type",
                    "target_best_analysis_base_start",
                    "target_best_analysis_base_end",
                    "target_best_integrated_analysis",
                    "target_best_product_basis",
                    "target_best_month_pills",
                    "target_best_month_multiselect",
                }
                or key.startswith("target_best_inc_")
                or key.startswith("target_best_exc_")
            ]
            for key in widget_keys:
                del st.session_state[key]
            st.session_state.target_best_analysis_notice = (
                "타겟별 베스트 분석 조건을 초기화했습니다."
            )
            st.rerun()

        if apply_clicked:
            st.session_state.target_best_analysis_applied = {
                "mode": target_best_draft["mode"],
                "send_type": target_best_draft["send_type"],
                "base_start": target_best_draft["base_start"],
                "base_end": target_best_draft["base_end"],
                "include_ranges": [dict(item) for item in target_best_draft["include_ranges"]],
                "exclude_ranges": [dict(item) for item in target_best_draft["exclude_ranges"]],
            }
            st.session_state.target_best_analysis_notice = (
                "타겟별 베스트 분석 조건을 적용했습니다."
            )
            st.rerun()

        target_best_applied = st.session_state.target_best_analysis_applied
        target_best_start = target_best_applied["base_start"]
        target_best_end = target_best_applied["base_end"]
        target_best_filtered_products = apply_home_analysis_date_filter(
            products,
            target_best_applied["mode"],
            target_best_start,
            target_best_end,
            target_best_applied["include_ranges"],
            target_best_applied["exclude_ranges"],
        )
        target_best_filtered_products = apply_home_send_type_filter(
            target_best_filtered_products,
            target_best_applied.get("send_type", "전체"),
        )
        # 1~12월 다중선택: 선택이 없으면 전체 월, 복수 선택 시 해당 월을 합산합니다.
        st.markdown("**🗓️ 월 선택**")
        target_best_month_options = [f"{month:02d}월" for month in range(1, 13)]
        if hasattr(st, "pills"):
            target_best_selected_month_labels = st.pills(
                "월 선택",
                target_best_month_options,
                selection_mode="multi",
                key="target_best_month_pills",
                label_visibility="collapsed",
            ) or []
        else:
            target_best_selected_month_labels = st.multiselect(
                "월 선택",
                target_best_month_options,
                key="target_best_month_multiselect",
                placeholder="선택하지 않으면 전체 월",
                label_visibility="collapsed",
            )
        target_best_selected_months = tuple(
            sorted(int(str(label).replace("월", "")) for label in target_best_selected_month_labels)
        )
        if target_best_selected_months:
            target_best_month_values = pd.to_datetime(
                target_best_filtered_products.get("_date"), errors="coerce"
            ).dt.month
            target_best_filtered_products = target_best_filtered_products.loc[
                target_best_month_values.isin(target_best_selected_months)
            ].copy()
            target_best_month_text = " + ".join(
                f"{month:02d}월" for month in target_best_selected_months
            ) + " 합계"
        else:
            target_best_month_text = "전체 월"

        target_best_signature = (
            str(target_best_applied.get("mode", "전체")),
            str(target_best_applied.get("send_type", "전체")),
            bool(target_best_integrated),
            target_best_selected_months,
            str(target_best_start),
            str(target_best_end),
            _range_signature(target_best_applied.get("include_ranges", [])),
            _range_signature(
                target_best_applied.get("exclude_ranges", []),
                include_reason=True,
            ),
        )

        target_best_views = _menu_cache_get(
            "target_best_product_views_v2",
            target_best_signature,
            lambda: (
                _build_target_best_integrated_views(
                    target_best_filtered_products, target_best_start, target_best_end
                )
                if target_best_integrated
                else _build_target_best_product_views(
                    target_best_filtered_products, target_best_start, target_best_end
                )
            ),
            max_entries=12,
        )

        target_best_groups = [
            ("전체", "전체"),
            ("남성", "3040"),
            ("남성", "5060"),
            ("여성", "3040"),
            ("여성", "5060"),
        ]
        st.caption(
            f"조회 기간 {pd.Timestamp(target_best_start).strftime('%Y-%m-%d')} ~ "
            f"{pd.Timestamp(target_best_end).strftime('%Y-%m-%d')} · "
            f"발송유형 {target_best_applied.get('send_type', '전체')} · "
            f"선택월 {target_best_month_text} · "
            f"집계기준 {target_best_basis} · "
            f"각 타겟 내 주문금액 높은 순"
        )

        # 전체 및 네 타겟을 상단 가로 탭으로 전환합니다.
        # 표는 전체 폭을 그대로 사용해 요청 컬럼의 가독성을 유지합니다.
        target_best_tabs = st.tabs([
            "전체",
            "남성 3040",
            "남성 5060",
            "여성 3040",
            "여성 5060",
        ])

        raw_gender = target_best_filtered_products.get(
            "성별", pd.Series("", index=target_best_filtered_products.index)
        ).fillna("").astype(str).str.strip()
        raw_age = target_best_filtered_products.get(
            "연령", pd.Series("", index=target_best_filtered_products.index)
        ).map(clean_identifier_value)
        target_best_key_token = hashlib.sha1(
            repr(target_best_signature).encode("utf-8")
        ).hexdigest()[:10]

        for target_tab, (gender, age) in zip(target_best_tabs, target_best_groups):
            with target_tab:
                view = target_best_views.get((gender, age), pd.DataFrame())
                if gender == "전체":
                    raw_target = target_best_filtered_products.copy()
                    target_title = "전체"
                else:
                    raw_target = target_best_filtered_products.loc[
                        raw_gender.eq(gender) & raw_age.eq(age)
                    ].copy()
                    target_title = f"{gender} {age}"
                total_amount = (
                    pd.to_numeric(raw_target.get("주문금액", 0), errors="coerce").fillna(0).sum()
                    if not raw_target.empty else 0
                )

                st.markdown(
                    f'<div class="subsection-title">{target_title} '
                    f'<span style="font-size:13px;color:#6b7280;font-weight:600;">'
                    f"· {len(view):,}{'개 상품' if target_best_integrated else '건'} "
                    f'· 주문금액 {format_integer_price(total_amount)}원</span></div>',
                    unsafe_allow_html=True,
                )
                if view.empty:
                    st.info(f"선택 기간의 {target_title} 상품 실적이 없습니다.")
                else:
                    selectable_dataframe(
                        view,
                        key=f"target_best_{gender}_{age}_{target_best_key_token}",
                        use_container_width=True,
                        hide_index=True,
                        height=min(900, 42 + len(view) * 35),
                    )

elif menu == "상품구성비교":
    st.markdown('<div class="subsection-title">상품 편성 분석</div>', unsafe_allow_html=True)
    st.caption(
        "개수·비중은 선택한 조회 기간의 편성 상품 행 기준 · "
        "최저가 미확보는 발송일 최저가보다 멤버십 혜택가가 높은 상품 · "
        "시작일·종료일 모두 집계에 포함"
    )

    # URL 공유 및 월 머리글 이동 시에도 선택한 유형을 유지합니다.
    product_mix_type_query = _get_query_param("mix_type").strip().upper()
    if product_mix_type_query not in {"MMS", "RCS"}:
        product_mix_type_query = "전체"
    if st.session_state.get("product_mix_send_type") != product_mix_type_query:
        st.session_state["product_mix_send_type"] = product_mix_type_query

    def _on_product_mix_type_change():
        st.query_params["mix_type"] = st.session_state["product_mix_send_type"]

    # 전체 선택 시 한 기간당 MMS/RCS 두 열(구분) 또는 합산 한 열(합산)로 볼 수 있습니다.
    # URL을 공유하거나 월 머리글을 클릭해도 표시 방식을 유지합니다.
    _mix_view_query = _get_query_param("mix_view").strip().lower()
    _mix_view_query = "합산" if _mix_view_query == "combined" else "구분"
    if st.session_state.get("product_mix_display_mode") != _mix_view_query:
        st.session_state["product_mix_display_mode"] = _mix_view_query

    def _on_product_mix_display_change():
        st.query_params["mix_view"] = (
            "combined" if st.session_state["product_mix_display_mode"] == "합산" else "split"
        )

    _mix_type_col, _mix_display_col = st.columns([1.2, 1.0], gap="large")
    with _mix_type_col:
        st.radio(
            "발송 유형",
            options=["전체", "MMS", "RCS"],
            key="product_mix_send_type",
            horizontal=True,
            on_change=_on_product_mix_type_change,
        )
    product_mix_send_type = st.session_state["product_mix_send_type"]
    with _mix_display_col:
        st.radio(
            "표시 방식",
            options=["구분", "합산"],
            key="product_mix_display_mode",
            horizontal=True,
            disabled=product_mix_send_type != "전체",
            help="전체 선택 시 구분은 MMS/RCS를 별도 열로, 합산은 한 열로 표시합니다.",
            on_change=_on_product_mix_display_change,
        )
    product_mix_display_mode = st.session_state["product_mix_display_mode"]

    # 기간 설정: 상품/발송 RAW 모두 동일하게 필터링해야 월별·주차별 합계가 일치합니다.
    product_mix_date_sources = []
    for _mix_source in (products, sends):
        if isinstance(_mix_source, pd.DataFrame) and "_date" in _mix_source.columns:
            _mix_valid = pd.to_datetime(_mix_source["_date"], errors="coerce").dropna()
            if not _mix_valid.empty:
                product_mix_date_sources.extend([_mix_valid.min(), _mix_valid.max()])
    if product_mix_date_sources:
        product_mix_data_min = pd.Timestamp(min(product_mix_date_sources)).date()
        product_mix_data_max = pd.Timestamp(max(product_mix_date_sources)).date()
    else:
        product_mix_data_min = product_mix_data_max = datetime.now().date()

    product_mix_calendar_min = datetime(
        min(2026, product_mix_data_min.year, datetime.now().year), 1, 1
    ).date()
    product_mix_calendar_max = datetime(
        max(2026, product_mix_data_max.year, datetime.now().year), 12, 31
    ).date()

    def _product_mix_query_date(raw):
        try:
            parsed = pd.Timestamp(str(raw).strip())
            result = parsed.date()
            return result if product_mix_calendar_min <= result <= product_mix_calendar_max else None
        except (TypeError, ValueError, OverflowError):
            return None

    _mix_raw_start = _get_query_param("mix_start").strip()
    _mix_raw_end = _get_query_param("mix_end").strip()
    _mix_url_token = (_mix_raw_start, _mix_raw_end)
    _mix_query_start = _product_mix_query_date(_mix_raw_start) if _mix_raw_start else None
    _mix_query_end = _product_mix_query_date(_mix_raw_end) if _mix_raw_end else None
    _mix_url_period = (
        (_mix_query_start, _mix_query_end)
        if _mix_query_start and _mix_query_end and _mix_query_start <= _mix_query_end
        else None
    )
    # URL이 바뀐 경우(월 제목 이동/공유 URL 진입)만 적용 기간과 입력칸을 동기화합니다.
    # 날짜를 입력하는 도중에는 현재 적용된 기간을 변경하지 않습니다.
    if st.session_state.get("product_mix_last_url_period") != _mix_url_token or \
            "product_mix_applied_period" not in st.session_state:
        _mix_new_period = _mix_url_period or (product_mix_data_min, product_mix_data_max)
        st.session_state["product_mix_applied_period"] = _mix_new_period
        st.session_state["product_mix_start_widget"] = _mix_new_period[0]
        st.session_state["product_mix_end_widget"] = _mix_new_period[1]
        st.session_state["product_mix_last_url_period"] = _mix_url_token

    _mix_applied_start, _mix_applied_end = st.session_state["product_mix_applied_period"]
    if "product_mix_start_widget" not in st.session_state:
        st.session_state["product_mix_start_widget"] = _mix_applied_start
    if "product_mix_end_widget" not in st.session_state:
        st.session_state["product_mix_end_widget"] = _mix_applied_end

    st.markdown("**📅 조회 기간**")
    _mix_start_col, _mix_sep_col, _mix_end_col, _mix_apply_col, _mix_reset_col = st.columns(
        [1.25, 0.08, 1.25, 0.62, 0.62], gap="small", vertical_alignment="bottom"
    )
    with _mix_start_col:
        _mix_draft_start = st.date_input(
            "시작일", min_value=product_mix_calendar_min,
            max_value=product_mix_calendar_max, format="YYYY-MM-DD",
            key="product_mix_start_widget", label_visibility="collapsed",
        )
    with _mix_sep_col:
        st.markdown("<div style='text-align:center;padding-bottom:9px;'>~</div>", unsafe_allow_html=True)
    with _mix_end_col:
        _mix_draft_end = st.date_input(
            "종료일", min_value=product_mix_calendar_min,
            max_value=product_mix_calendar_max, format="YYYY-MM-DD",
            key="product_mix_end_widget", label_visibility="collapsed",
        )
    _mix_invalid = _mix_draft_start > _mix_draft_end
    with _mix_apply_col:
        _mix_apply_clicked = st.button(
            "✔ 적용", key="product_mix_period_apply",
            use_container_width=True, disabled=_mix_invalid,
        )
    with _mix_reset_col:
        _mix_reset_clicked = st.button(
            "↺ 초기화", key="product_mix_period_reset", use_container_width=True,
        )
    if _mix_invalid:
        st.warning("조회 시작일은 종료일보다 늦을 수 없습니다.")

    if _mix_reset_clicked:
        _mix_applied_start, _mix_applied_end = product_mix_data_min, product_mix_data_max
        st.session_state["product_mix_applied_period"] = (_mix_applied_start, _mix_applied_end)
        _mix_new_token = (_mix_applied_start.isoformat(), _mix_applied_end.isoformat())
        st.query_params["mix_start"] = _mix_new_token[0]
        st.query_params["mix_end"] = _mix_new_token[1]
        st.session_state["product_mix_last_url_period"] = _mix_new_token
        # 이미 생성된 Streamlit 위젯은 직접 수정하지 않고 다음 실행에서 새로 생성합니다.
        st.session_state.pop("product_mix_start_widget", None)
        st.session_state.pop("product_mix_end_widget", None)
        st.rerun()
    if _mix_apply_clicked and not _mix_invalid:
        _mix_applied_start, _mix_applied_end = _mix_draft_start, _mix_draft_end
        st.session_state["product_mix_applied_period"] = (_mix_applied_start, _mix_applied_end)
        _mix_new_token = (_mix_applied_start.isoformat(), _mix_applied_end.isoformat())
        st.query_params["mix_start"] = _mix_new_token[0]
        st.query_params["mix_end"] = _mix_new_token[1]
        st.session_state["product_mix_last_url_period"] = _mix_new_token

    # 양쪽 RAW를 필터링한 뒤 기존 분리집계 함수를 그대로 이용합니다.
    _mix_start_ts = pd.Timestamp(_mix_applied_start)
    _mix_end_ts = pd.Timestamp(_mix_applied_end)
    _mix_products = products.loc[
        pd.to_datetime(products["_date"], errors="coerce").dt.normalize()
        .between(_mix_start_ts, _mix_end_ts, inclusive="both")
    ].copy() if "_date" in products.columns else products.iloc[0:0].copy()
    _mix_sends = sends.loc[
        pd.to_datetime(sends["_date"], errors="coerce").dt.normalize()
        .between(_mix_start_ts, _mix_end_ts, inclusive="both")
    ].copy() if "_date" in sends.columns else sends.iloc[0:0].copy()

    st.caption(
        f"조회 기간: {_mix_applied_start:%Y-%m-%d} ~ {_mix_applied_end:%Y-%m-%d}"
        f" · 발송 유형: {product_mix_send_type}"
        + (f" · 표시 방식: {product_mix_display_mode}" if product_mix_send_type == "전체" else "")
    )

    product_mix_selected_query = _get_query_param("mix_month").strip()
    product_mix_data_version = st.session_state.get("data_version")
    if not product_mix_data_version:
        product_mix_data_version = f"session:{id(products)}:{len(products)}:{id(sends)}:{len(sends)}"
    product_mix_bundle = _menu_cache_get(
        "product_mix_comparison_monthly_metrics_v4_target_new",
        (
            str(product_mix_data_version), product_mix_selected_query, product_mix_send_type,
            _mix_applied_start.isoformat(), _mix_applied_end.isoformat(),
        ),
        lambda: _build_product_mix_comparison(
            _mix_products, _mix_sends, product_mix_selected_query, product_mix_send_type
        ),
        max_entries=16,
    )

    product_mix_months = product_mix_bundle.get("months", [])
    product_mix_selected = product_mix_bundle.get("selected_month", "")
    product_mix_monthly = product_mix_bundle.get("monthly", pd.DataFrame())
    if not product_mix_months or product_mix_monthly.empty:
        st.info(f"{product_mix_send_type} 유형에 해당하는 상품 구성 비교 데이터가 없습니다.")
    else:
        st.markdown(
            '<div class="subsection-title">월별 상품 구성 비교</div>',
            unsafe_allow_html=True,
        )
        st.caption("월 머릿말을 누르면 해당 월의 주차별 비교표가 아래에 표시됩니다.")
        st.markdown(
            _product_mix_comparison_html(
                product_mix_monthly,
                product_mix_months,
                selected_key=product_mix_selected,
                clickable_months=True,
                send_type=product_mix_send_type,
                monthly_view=True,
                date_start=_mix_applied_start.isoformat(),
                date_end=_mix_applied_end.isoformat(),
                display_mode=product_mix_display_mode,
            ),
            unsafe_allow_html=True,
        )

        selected_month_row = product_mix_monthly[
            product_mix_monthly["구간"].astype(str).eq(product_mix_selected)
        ]
        selected_month_label = (
            str(selected_month_row.iloc[0].get("표시명", product_mix_selected))
            if not selected_month_row.empty else product_mix_selected
        )
        st.markdown(
            f'<div class="subsection-title">{_html.escape(selected_month_label)} 주차별 상품 구성 비교</div>',
            unsafe_allow_html=True,
        )
        product_mix_weekly = product_mix_bundle.get("weekly", pd.DataFrame())
        product_mix_weeks = product_mix_bundle.get("weeks", [])
        if product_mix_weekly.empty or not product_mix_weeks:
            st.info(f"{selected_month_label}에 표시할 주차 데이터가 없습니다.")
        else:
            st.markdown(
                _product_mix_comparison_html(
                    product_mix_weekly,
                    product_mix_weeks,
                    selected_key="",
                    clickable_months=False,
                    send_type=product_mix_send_type,
                    display_mode=product_mix_display_mode,
                ),
                unsafe_allow_html=True,
            )

elif menu == "SEG분석":
    st.caption("🔗 현재 브라우저 주소를 그대로 공유하면 SEG 전후 비교 화면으로 바로 연결됩니다.")
    st.markdown('<div class="section-title">SEG 전후 비교</div>', unsafe_allow_html=True)
    st.caption("AS-IS와 TO-BE 기간을 각각 지정해 CTR·SPM·만건당 성과와 SEG별 이동을 비교합니다.")

    st.markdown("""
    <style>
      .segv-kpi-card {background:#fff;border:1px solid #dfe4ec;border-radius:11px;padding:11px 14px;min-height:78px;box-shadow:0 2px 8px rgba(25,42,70,.035)}
      .segv-kpi-label {font-size:14px;color:#5b6472;font-weight:850;margin-bottom:4px}
      .segv-kpi-flow {font-size:21px;color:#111827;font-weight:900;line-height:1.22;white-space:nowrap}
      .segv-kpi-flow .asis {color:#59616d}.segv-kpi-flow .arrow {color:#9aa2ae;padding:0 5px}.segv-kpi-flow .tobe {color:#5b3fd4}
      .segv-kpi-delta {font-size:14px;font-weight:900;margin-top:4px}.segv-kpi-delta.up{color:#d11f1f}.segv-kpi-delta.down{color:#1e5dcc}.segv-kpi-delta.flat{color:#111827}
      .segv-section-note {font-size:12px;color:#64748b;font-weight:750;margin-left:7px;letter-spacing:-.1px}
      .segv-trend-summary {display:flex;align-items:baseline;justify-content:space-between;gap:10px;padding:8px 11px 6px;margin:0 0 4px;border:1px solid #e2e6ed;border-radius:9px;background:#fff;box-shadow:0 1px 5px rgba(25,42,70,.025)}
      .segv-trend-name {font-size:16px;font-weight:900;color:#111827;white-space:nowrap}
      .segv-trend-values {font-size:15px;font-weight:900;text-align:right;white-space:nowrap}
      .segv-trend-values .asis {color:#59616d}.segv-trend-values .arrow {color:#9aa2ae;padding:0 4px}.segv-trend-values .tobe {color:#5b3fd4}.segv-trend-values .up {color:#d11f1f;margin-left:7px}.segv-trend-values .down {color:#1e5dcc;margin-left:7px}.segv-trend-values .flat {color:#111827;margin-left:7px}
      .segv-period-note {font-size:13px;color:#475569;font-weight:800;margin:-2px 0 7px}
    </style>
    """, unsafe_allow_html=True)

    seg_date_series = sends["_date"] if "_date" in sends.columns else pd.Series(dtype="datetime64[ns]")
    seg_valid_dates = pd.to_datetime(seg_date_series, errors="coerce").dropna()
    if seg_valid_dates.empty:
        st.info("SEG 전후 비교에 사용할 발송일 데이터가 없습니다.")
    else:
        seg_data_min = seg_valid_dates.min().date()
        seg_data_max = seg_valid_dates.max().date()
        seg_calendar_year_min = min(seg_data_min.year, 2026, datetime.now().year)
        seg_calendar_year_max = max(seg_data_max.year, 2026, datetime.now().year)
        seg_calendar_min = datetime(seg_calendar_year_min, 1, 1).date()
        seg_calendar_max = datetime(seg_calendar_year_max, 12, 31).date()

        preferred_tobe_start = pd.Timestamp("2026-07-08").date()
        if seg_data_min < preferred_tobe_start <= seg_data_max:
            default_asis = (seg_data_min, preferred_tobe_start - pd.Timedelta(days=1))
            default_tobe = (preferred_tobe_start, seg_data_max)
            default_asis = (default_asis[0], pd.Timestamp(default_asis[1]).date())
        else:
            span_days = max(1, (pd.Timestamp(seg_data_max) - pd.Timestamp(seg_data_min)).days)
            split = (pd.Timestamp(seg_data_min) + pd.Timedelta(days=max(1, span_days // 2))).date()
            default_asis = (seg_data_min, max(seg_data_min, (pd.Timestamp(split) - pd.Timedelta(days=1)).date()))
            default_tobe = (split, seg_data_max)

        def _segv_range(value, fallback):
            if isinstance(value, (list, tuple)) and len(value) == 2:
                a, b = value
            elif isinstance(value, (list, tuple)) and len(value) == 1:
                a = b = value[0]
            elif value:
                a = b = value
            else:
                a, b = fallback
            if a > b:
                a, b = b, a
            return a, b

        p1, p2 = st.columns(2, gap="small")
        with p1:
            asis_period = st.date_input(
                "AS-IS 기간",
                value=default_asis,
                min_value=seg_calendar_min,
                max_value=seg_calendar_max,
                format="YYYY-MM-DD",
                key="seg_effect_asis_period",
            )
        with p2:
            tobe_period = st.date_input(
                "TO-BE 기간",
                value=default_tobe,
                min_value=seg_calendar_min,
                max_value=seg_calendar_max,
                format="YYYY-MM-DD",
                key="seg_effect_tobe_period",
            )

        asis_start, asis_end = _segv_range(asis_period, default_asis)
        tobe_start, tobe_end = _segv_range(tobe_period, default_tobe)

        st.markdown('<div class="subsection-title" style="margin-top:10px;">발송 방식</div>', unsafe_allow_html=True)
        channel_cols = st.columns([0.16, 0.16, 0.68], gap="small")
        with channel_cols[0]:
            seg_include_mms = st.checkbox("MMS", value=True, key="seg_effect_channel_mms")
        with channel_cols[1]:
            seg_include_rcs = st.checkbox("RCS", value=True, key="seg_effect_channel_rcs")
        selected_seg_channels = []
        if seg_include_mms:
            selected_seg_channels.append("MMS")
        if seg_include_rcs:
            selected_seg_channels.append("RCS")
        if not selected_seg_channels:
            st.warning("발송 방식을 1개 이상 선택해주세요.")

        # AS-IS / TO-BE 각각 여러 개의 제외 기간을 등록할 수 있습니다.
        # 제외 범위가 서로 겹치면 합집합으로 한 번만 제외하며, 분석기간 밖 날짜는 자동으로 무시합니다.
        for _side, _base_start in [("asis", asis_start), ("tobe", tobe_start)]:
            _ranges_key = f"seg_effect_{_side}_exclude_ranges"
            _next_key = f"seg_effect_{_side}_exclude_next_id"
            if _ranges_key not in st.session_state:
                st.session_state[_ranges_key] = [{"id": 1, "start": _base_start, "end": _base_start}]
            if _next_key not in st.session_state:
                st.session_state[_next_key] = 2

        def _segv_safe_date(value, fallback):
            parsed = pd.to_datetime(value, errors="coerce")
            if pd.isna(parsed):
                return fallback
            return parsed.date()

        def _segv_render_exclusion_editor(side_label, side_key, enabled, base_start):
            ranges_key = f"seg_effect_{side_key}_exclude_ranges"
            next_key = f"seg_effect_{side_key}_exclude_next_id"
            ranges = st.session_state.get(ranges_key, [])
            if not ranges:
                ranges = [{"id": 1, "start": base_start, "end": base_start}]
                st.session_state[ranges_key] = ranges
                st.session_state[next_key] = max(2, int(st.session_state.get(next_key, 2)))

            for item in ranges:
                item["start"] = _segv_safe_date(item.get("start"), base_start)
                item["end"] = _segv_safe_date(item.get("end"), base_start)

            if not enabled:
                return ranges

            with st.expander(f"{side_label} 제외 기간 ({len(ranges)}개)", expanded=True):
                delete_id = None
                for idx, item in enumerate(ranges, start=1):
                    row = st.columns([0.12, 1, 0.08, 1, 0.32])
                    row[0].markdown(f"**{idx}**")
                    item["start"] = row[1].date_input(
                        f"{side_label} 제외 시작일 {idx}",
                        value=item["start"],
                        min_value=seg_calendar_min,
                        max_value=seg_calendar_max,
                        format="YYYY-MM-DD",
                        key=f"seg_effect_{side_key}_exc_start_{item['id']}",
                        label_visibility="collapsed",
                    )
                    row[2].markdown("<div style='text-align:center;padding-top:8px;'>~</div>", unsafe_allow_html=True)
                    item["end"] = row[3].date_input(
                        f"{side_label} 제외 종료일 {idx}",
                        value=item["end"],
                        min_value=seg_calendar_min,
                        max_value=seg_calendar_max,
                        format="YYYY-MM-DD",
                        key=f"seg_effect_{side_key}_exc_end_{item['id']}",
                        label_visibility="collapsed",
                    )
                    if row[4].button(
                        "삭제",
                        key=f"seg_effect_{side_key}_exc_del_{item['id']}",
                        use_container_width=True,
                        disabled=len(ranges) <= 1,
                    ):
                        delete_id = item["id"]

                if delete_id is not None:
                    st.session_state[ranges_key] = [x for x in ranges if x["id"] != delete_id]
                    st.rerun()

                if st.button(
                    f"＋ {side_label} 제외 기간 추가",
                    key=f"seg_effect_{side_key}_exc_add",
                    use_container_width=True,
                ):
                    new_id = int(st.session_state.get(next_key, 2))
                    st.session_state[next_key] = new_id + 1
                    st.session_state[ranges_key].append({
                        "id": new_id,
                        "start": base_start,
                        "end": base_start,
                    })
                    st.rerun()

            return st.session_state.get(ranges_key, ranges)

        ex1, ex2 = st.columns(2, gap="small")
        with ex1:
            asis_exclude_enabled = st.checkbox(
                "AS-IS 제외 기간 사용",
                value=False,
                key="seg_effect_asis_exclude_enabled",
            )
            asis_exclude_ranges = _segv_render_exclusion_editor(
                "AS-IS", "asis", asis_exclude_enabled, asis_start
            )
        with ex2:
            tobe_exclude_enabled = st.checkbox(
                "TO-BE 제외 기간 사용",
                value=False,
                key="seg_effect_tobe_exclude_enabled",
            )
            tobe_exclude_ranges = _segv_render_exclusion_editor(
                "TO-BE", "tobe", tobe_exclude_enabled, tobe_start
            )

        def _segv_collect_exclusions(ranges, base_start, base_end, enabled):
            if not enabled:
                return [], 0
            valid = []
            invalid_count = 0
            base_start_ts = pd.Timestamp(base_start).normalize()
            base_end_ts = pd.Timestamp(base_end).normalize()
            for item in ranges or []:
                start_ts = pd.to_datetime(item.get("start"), errors="coerce")
                end_ts = pd.to_datetime(item.get("end"), errors="coerce")
                if pd.isna(start_ts) or pd.isna(end_ts) or start_ts > end_ts:
                    invalid_count += 1
                    continue
                clipped_start = max(start_ts.normalize(), base_start_ts)
                clipped_end = min(end_ts.normalize(), base_end_ts)
                if clipped_start <= clipped_end:
                    valid.append((clipped_start, clipped_end))
            return valid, invalid_count

        asis_exclusions, asis_invalid_exclusions = _segv_collect_exclusions(
            asis_exclude_ranges, asis_start, asis_end, asis_exclude_enabled
        )
        tobe_exclusions, tobe_invalid_exclusions = _segv_collect_exclusions(
            tobe_exclude_ranges, tobe_start, tobe_end, tobe_exclude_enabled
        )

        if asis_invalid_exclusions:
            st.warning(f"AS-IS 제외 기간 중 시작일이 종료일보다 늦은 {asis_invalid_exclusions}개 구간은 적용하지 않습니다.")
        if tobe_invalid_exclusions:
            st.warning(f"TO-BE 제외 기간 중 시작일이 종료일보다 늦은 {tobe_invalid_exclusions}개 구간은 적용하지 않습니다.")

        def _segv_exclusion_note(exclusions):
            if not exclusions:
                return ""
            first_start, first_end = exclusions[0]
            text = f"제외 {len(exclusions)}개 · {first_start:%Y-%m-%d}~{first_end:%m-%d}"
            if len(exclusions) > 1:
                text += f" 외 {len(exclusions) - 1}건"
            return text

        period_parts = [
            f"AS-IS {asis_start:%Y-%m-%d} ~ {asis_end:%Y-%m-%d}",
            f"TO-BE {tobe_start:%Y-%m-%d} ~ {tobe_end:%Y-%m-%d}",
        ]
        asis_exclusion_note = _segv_exclusion_note(asis_exclusions)
        tobe_exclusion_note = _segv_exclusion_note(tobe_exclusions)
        if asis_exclusion_note:
            period_parts[0] += f" · {asis_exclusion_note}"
        if tobe_exclusion_note:
            period_parts[1] += f" · {tobe_exclusion_note}"
        channel_note = " + ".join(selected_seg_channels) if selected_seg_channels else "미선택"
        st.markdown(
            f'<div class="segv-period-note">{period_parts[0]} &nbsp; / &nbsp; {period_parts[1]} &nbsp; · &nbsp; 발송방식 {channel_note}</div>',
            unsafe_allow_html=True,
        )

        asis_df = _segv_prepare_period(sends, asis_start, asis_end, promotions, False)
        tobe_df = _segv_prepare_period(sends, tobe_start, tobe_end, promotions, False)
        if selected_seg_channels:
            asis_df = asis_df[asis_df["_channel"].isin(selected_seg_channels)].copy()
            tobe_df = tobe_df[tobe_df["_channel"].isin(selected_seg_channels)].copy()
        else:
            asis_df = asis_df.iloc[0:0].copy()
            tobe_df = tobe_df.iloc[0:0].copy()

        def _segv_apply_exclusions(df, exclusions):
            if df is None or df.empty or not exclusions:
                return df.copy() if isinstance(df, pd.DataFrame) else pd.DataFrame()
            dates = pd.to_datetime(df["_date"], errors="coerce").dt.normalize()
            excluded_mask = pd.Series(False, index=df.index, dtype=bool)
            for start_ts, end_ts in exclusions:
                excluded_mask |= dates.between(start_ts, end_ts, inclusive="both")
            return df.loc[~excluded_mask].copy()

        asis_df = _segv_apply_exclusions(asis_df, asis_exclusions)
        tobe_df = _segv_apply_exclusions(tobe_df, tobe_exclusions)

        if asis_df.empty or tobe_df.empty:
            if asis_df.empty:
                st.error("선택한 AS-IS 기간·발송방식에 분석 가능한 데이터가 없습니다.")
            if tobe_df.empty:
                st.error("선택한 TO-BE 기간·발송방식에 분석 가능한 데이터가 없습니다.")
        else:
            a_sum = _segv_summary(asis_df)
            b_sum = _segv_summary(tobe_df)
            a_group = _segv_group_summary(asis_df)
            b_group = _segv_group_summary(tobe_df)
            compare_df = _segv_compare_table(a_group, b_group)
            conclusion1, conclusion2, improved_seg_count, comparable_seg_count = _segv_top_conclusion(a_sum, b_sum, compare_df)

            # ① 개선 효과 요약: 2개씩 2줄
            st.markdown('<div class="subsection-title">① 개선 효과 요약</div>', unsafe_allow_html=True)
            metric_specs = [
                ("CTR", a_sum["ctr"] * 100, b_sum["ctr"] * 100, "pct"),
                ("SPM", a_sum["spm"], b_sum["spm"], "won"),
                ("주문금액/만건", a_sum["amount_10k"], b_sum["amount_10k"], "won"),
                ("주문건수/만건", a_sum["orders_10k"], b_sum["orders_10k"], "count"),
            ]
            krows = [st.columns(2, gap="small"), st.columns(2, gap="small")]
            for idx, (label, av, bv, kind) in enumerate(metric_specs):
                col = krows[idx // 2][idx % 2]
                rel = _segv_relative_delta(bv, av)
                if kind == "pct":
                    at, bt, dt = f"{av:.1f}%", f"{bv:.1f}%", f"{bv-av:+.1f}%p"
                elif kind == "count":
                    at, bt, dt = f"{av:.1f}건", f"{bv:.1f}건", f"{bv-av:+.1f}건"
                else:
                    at, bt, dt = f"{av:,.0f}원", f"{bv:,.0f}원", f"{bv-av:+,.0f}원"
                if rel is not None and kind != "pct":
                    dt += f" · {rel*100:+.1f}%"
                delta_cls = "up" if bv > av else ("down" if bv < av else "flat")
                col.markdown(
                    '<div class="segv-kpi-card">'
                    f'<div class="segv-kpi-label">{label}</div>'
                    f'<div class="segv-kpi-flow"><span class="asis">{at}</span><span class="arrow">→</span><span class="tobe">{bt}</span></div>'
                    f'<div class="segv-kpi-delta {delta_cls}">{dt}</div></div>', unsafe_allow_html=True,
                )
            st.markdown(
                '<div class="insight-box" style="padding:10px 14px;margin-top:6px;">'
                f'<div style="font-weight:900;font-size:14px;margin-bottom:2px;">{_html.escape(conclusion1)}</div>'
                f'<div style="color:#3f4b5b;font-size:13px;font-weight:700;">{_html.escape(conclusion2)}</div>'
                '</div>', unsafe_allow_html=True,
            )

            st.markdown(
                '<div class="subsection-title">② SEG별 전후 비교 '
                '<span class="segv-section-note">회색=AS-IS / 보라=TO-BE / 증감은 빨강=개선·파랑=감소 · 전체 해제 시 성별·연령대 합산</span></div>',
                unsafe_allow_html=True,
            )
            seg_filter_cols = st.columns([0.13, 0.13, 0.13, 0.61], gap="small")
            with seg_filter_cols[0]:
                show_seg1 = st.checkbox("SEG1", value=True, key="seg_compare_show_seg1")
            with seg_filter_cols[1]:
                show_seg2 = st.checkbox("SEG2", value=True, key="seg_compare_show_seg2")
            with seg_filter_cols[2]:
                show_seg3 = st.checkbox("SEG3", value=True, key="seg_compare_show_seg3")

            selected_compare_segs = [
                seg_label
                for seg_label, checked in [
                    ("SEG1", show_seg1), ("SEG2", show_seg2), ("SEG3", show_seg3)
                ]
                if checked
            ]
            if selected_compare_segs:
                seg_compare_view = compare_df[
                    compare_df["SEG"].fillna("").astype(str).isin(selected_compare_segs)
                ].copy()
                comparison_html = _segv_compare_table_html(seg_compare_view, show_seg_column=True)
            else:
                target_compare_view = _segv_target_compare_table(asis_df, tobe_df)
                comparison_html = _segv_compare_table_html(target_compare_view, show_seg_column=False)
            st.markdown(comparison_html, unsafe_allow_html=True)

            st.markdown(
                '<div class="subsection-title">③ 전체 성과 추이 '
                '<span class="segv-section-note">회색 배경=AS-IS / 연보라 배경=TO-BE · 주차 라벨은 대각선 표시</span></div>',
                unsafe_allow_html=True,
            )
            a_week = _segv_weekly(asis_df)
            b_week = _segv_weekly(tobe_df)
            trend_specs = ["CTR", "SPM", "주문금액/만건", "주문건수/만건"]
            trend_rows = [st.columns(2, gap="small"), st.columns(2, gap="small")]
            metric_raw = {
                "CTR": (a_sum["ctr"], b_sum["ctr"]),
                "SPM": (a_sum["spm"], b_sum["spm"]),
                "주문금액/만건": (a_sum["amount_10k"], b_sum["amount_10k"]),
                "주문건수/만건": (a_sum["orders_10k"], b_sum["orders_10k"]),
            }
            for idx, metric in enumerate(trend_specs):
                col = trend_rows[idx // 2][idx % 2]
                with col:
                    av_text, bv_text, dv_text = _segv_metric_summary_values(a_sum, b_sum, metric)
                    raw_a, raw_b = metric_raw[metric]
                    delta_cls = "up" if raw_b > raw_a else ("down" if raw_b < raw_a else "flat")
                    st.markdown(
                        '<div class="segv-trend-summary">'
                        f'<div class="segv-trend-name">{metric}</div>'
                        f'<div class="segv-trend-values"><span class="asis">{av_text}</span><span class="arrow">→</span>'
                        f'<span class="tobe">{bv_text}</span><span class="{delta_cls}">{dv_text}</span></div>'
                        '</div>', unsafe_allow_html=True,
                    )
                    st.plotly_chart(
                        _segv_metric_chart(a_week, b_week, metric, pd.Timestamp(tobe_start), compact=True),
                        use_container_width=True,
                        config={"displayModeBar": False, "responsive": True},
                        key=f"seg_effect_trend_2x2_{idx}",
                    )

            st.markdown(
                '<div class="subsection-title">④ 타겟별 CTR·SPM 추이 '
                '<span class="segv-section-note">SEG1·2·3 주차별 추이 · 점선=AS-IS / 실선=TO-BE · 회색 배경=AS-IS / 연보라 배경=TO-BE</span></div>',
                unsafe_allow_html=True,
            )
            target_trend_groups = [
                ("남성", "3040"),
                ("여성", "3040"),
                ("남성", "5060"),
                ("여성", "5060"),
            ]
            target_trend_tabs = st.tabs([
                "남성 3040",
                "여성 3040",
                "남성 5060",
                "여성 5060",
            ])
            for target_tab, (gender, age) in zip(target_trend_tabs, target_trend_groups):
                with target_tab:
                    asis_target_mask = (
                        asis_df["_gender"].fillna("").astype(str).str.strip().eq(gender)
                        & asis_df["_age"].fillna("").astype(str).str.replace(r"\.0$", "", regex=True).str.strip().eq(age)
                    )
                    tobe_target_mask = (
                        tobe_df["_gender"].fillna("").astype(str).str.strip().eq(gender)
                        & tobe_df["_age"].fillna("").astype(str).str.replace(r"\.0$", "", regex=True).str.strip().eq(age)
                    )
                    if not asis_target_mask.any() and not tobe_target_mask.any():
                        st.info(f"선택 기간의 {gender} {age} SEG 데이터가 없습니다.")
                    else:
                        ctr_col, spm_col = st.columns(2, gap="small")
                        with ctr_col:
                            st.plotly_chart(
                                _segv_target_metric_chart(
                                    asis_df, tobe_df, gender, age, "CTR", pd.Timestamp(tobe_start)
                                ),
                                use_container_width=True,
                                config={"displayModeBar": False, "responsive": True},
                                key=f"seg_target_ctr_{gender}_{age}",
                            )
                        with spm_col:
                            st.plotly_chart(
                                _segv_target_metric_chart(
                                    asis_df, tobe_df, gender, age, "SPM", pd.Timestamp(tobe_start)
                                ),
                                use_container_width=True,
                                config={"displayModeBar": False, "responsive": True},
                                key=f"seg_target_spm_{gender}_{age}",
                            )

elif menu == "타겟분석":
    st.markdown('<div class="subsection-title">타겟 성과 분석</div>', unsafe_allow_html=True)

    target_date_range = st.date_input(
        "조회 기간",
        [sends["_date"].min().date(), sends["_date"].max().date()],
        key="target_analysis_date_range",
    )

    if len(target_date_range) == 2:
        target_start, target_end = target_date_range
    else:
        target_start = sends["_date"].min().date()
        target_end = sends["_date"].max().date()

    target_bundle = _menu_cache_get(
        "target_menu_bundle_v5_mix_categories",
        (str(target_start), str(target_end)),
        lambda: _build_target_menu_bundle(products, sends, target_start, target_end),
        max_entries=10,
    )
    target_sends = target_bundle["target_sends"]
    target_products = target_bundle["target_products"]

    if target_sends.empty:
        st.info("선택한 기간에 해당하는 발송 데이터가 없습니다.")
    else:
        gender_age_raw = target_bundle["gender_age_raw"]
        gender_age_seg_raw = target_bundle["gender_age_seg_raw"]

        st.markdown('<div class="subsection-title">타겟별 주요 성과</div>', unsafe_allow_html=True)
        st.dataframe(
            target_bundle["overview_view"],
            use_container_width=True,
            hide_index=True,
            height=650,
            column_config={
                "지표": st.column_config.TextColumn("지표", width="medium"),
                "전체": st.column_config.TextColumn("전체", width="medium"),
                "3040 남성": st.column_config.TextColumn("3040 남성", width="medium"),
                "5060 남성": st.column_config.TextColumn("5060 남성", width="medium"),
                "3040 여성": st.column_config.TextColumn("3040 여성", width="medium"),
                "5060 여성": st.column_config.TextColumn("5060 여성", width="medium"),
            },
            key=f"target_overview_{target_start}_{target_end}",
        )
        st.caption(
            "CTR: 유니크 클릭수 ÷ 발송 성공 건수 · CVR: 주문건수 ÷ 유니크 클릭수 · "
            "SPM: 주문금액 ÷ 발송 성공 건수 · 1회 주문금액·주문건수: 각 합계 ÷ 발송횟수 · "
            "객단가: 주문금액 ÷ 주문건수"
        )

        st.markdown('<div class="subsection-title">월별 타겟별 주요 성과</div>', unsafe_allow_html=True)
        target_monthly_view = _menu_cache_get(
            "target_monthly_overview_v3_mix_categories",
            (str(target_start), str(target_end)),
            lambda: _build_target_monthly_overview_table(target_sends, target_products),
            max_entries=10,
        )
        if target_monthly_view.empty:
            st.info("선택 기간에 해당하는 월별 발송 데이터가 없습니다.")
        else:
            # 월별 데이터를 한 표로 길게 나열하지 않고, 선택 월만 표시합니다.
            month_names = target_monthly_view["월"].drop_duplicates().tolist()
            month_tabs = st.tabs(month_names)
            for month_tab, month_name in zip(month_tabs, month_names):
                with month_tab:
                    month_table = target_monthly_view.loc[
                        target_monthly_view["월"].eq(month_name)
                    ].drop(columns="월").reset_index(drop=True)
                    st.dataframe(
                        month_table,
                        use_container_width=True,
                        hide_index=True,
                        height=650,
                        column_config={
                            "지표": st.column_config.TextColumn("지표", width="medium"),
                            "전체": st.column_config.TextColumn("전체", width="medium"),
                            "3040 남성": st.column_config.TextColumn("3040 남성", width="medium"),
                            "5060 남성": st.column_config.TextColumn("5060 남성", width="medium"),
                            "3040 여성": st.column_config.TextColumn("3040 여성", width="medium"),
                            "5060 여성": st.column_config.TextColumn("5060 여성", width="medium"),
                        },
                        key=f"target_monthly_overview_{month_name}_{target_start}_{target_end}",
                    )
            st.caption("월별 지표는 선택 기간 내 해당 월의 실적만 집계하며, 비율·평균은 월별 합계값으로 다시 계산합니다.")

        st.markdown('<div class="subsection-title">주차별 타겟별 주요 성과</div>', unsafe_allow_html=True)
        target_weekly_view = _menu_cache_get(
            "target_weekly_overview_v1_mix_categories",
            (str(target_start), str(target_end)),
            lambda: _build_target_weekly_overview_table(target_sends, target_products),
            max_entries=10,
        )
        if target_weekly_view.empty:
            st.info("선택 기간에 해당하는 주차별 발송 데이터가 없습니다.")
        else:
            target_week_names = target_weekly_view["주차"].drop_duplicates().tolist()
            selected_target_week = st.selectbox(
                "조회 주차", target_week_names, index=len(target_week_names) - 1,
                key="target_weekly_overview_select",
            )
            target_week_table = target_weekly_view.loc[
                target_weekly_view["주차"].eq(selected_target_week)
            ].drop(columns="주차").reset_index(drop=True)
            st.dataframe(
                target_week_table,
                use_container_width=True,
                hide_index=True,
                height=650,
                column_config={
                    "지표": st.column_config.TextColumn("지표", width="medium"),
                    "전체": st.column_config.TextColumn("전체", width="medium"),
                    "3040 남성": st.column_config.TextColumn("3040 남성", width="medium"),
                    "5060 남성": st.column_config.TextColumn("5060 남성", width="medium"),
                    "3040 여성": st.column_config.TextColumn("3040 여성", width="medium"),
                    "5060 여성": st.column_config.TextColumn("5060 여성", width="medium"),
                },
                key=f"target_weekly_overview_{selected_target_week}_{target_start}_{target_end}",
            )
        st.caption("상품 구성 6개 지표는 각 타겟에서 발송한 상품 행 기준 개수·비중입니다. 최저가·300만원 이상·100만원 미만 조건은 서로 중복될 수 있습니다.")

        st.markdown('<div class="subsection-title">타겟별 판매금액 상위·하위 10개 상품</div>', unsafe_allow_html=True)
        st.caption("선택 기간의 발송 상품별 판매금액 기준 · 0원 판매 상품 제외 · 동일 상품도 발송일이 다르면 각각 집계")
        target_rank_views = _menu_cache_get(
            "target_sales_rankings_v1",
            (str(target_start), str(target_end)),
            lambda: _build_target_product_sales_rankings(target_products),
            max_entries=10,
        )
        target_rank_names = ["전체", "3040 남성", "5060 남성", "3040 여성", "5060 여성"]
        target_rank_tabs = st.tabs(target_rank_names)
        target_rank_col_config = {
            "발송일": st.column_config.TextColumn("발송일", width="small"),
            "상품명": st.column_config.TextColumn("상품명", width="large"),
            "멤버십혜택가": st.column_config.TextColumn("멤버십혜택가", width="small"),
            "판매건수": st.column_config.TextColumn("판매건수", width="small"),
            "판매수량": st.column_config.TextColumn("판매수량", width="small"),
            "판매금액": st.column_config.TextColumn("판매금액", width="small"),
            "추가노출": st.column_config.TextColumn("추가노출", width="small"),
        }
        for target_tab, target_name in zip(target_rank_tabs, target_rank_names):
            with target_tab:
                top_view, low_view = target_rank_views.get(
                    target_name, (pd.DataFrame(), pd.DataFrame())
                )
                left_col, right_col = st.columns(2, gap="medium")
                for rank_col, rank_view, rank_title, rank_key in (
                    (left_col, top_view, "판매금액 상위 10개 상품", "top"),
                    (right_col, low_view, "판매금액 하위 10개 상품", "bottom"),
                ):
                    with rank_col:
                        st.markdown(f"**{target_name} {rank_title}**")
                        if rank_view.empty:
                            st.info("해당 기간에 판매금액이 있는 상품이 없습니다.")
                        else:
                            st.dataframe(
                                rank_view,
                                use_container_width=True,
                                hide_index=True,
                                height=425,
                                column_config=target_rank_col_config,
                                key=f"target_rank_{rank_key}_{target_name}_{target_start}_{target_end}",
                            )

        # 기존 성별·연령 및 SEG 상세 분석은 필요할 때 펼쳐서 사용할 수 있도록 보존합니다.
        with st.expander("성별·연령 / SEG별 상세 실적 및 발송 이력", expanded=False):

            st.markdown('<div class="subsection-title">성별·연령별 실적</div>', unsafe_allow_html=True)
            gender_age_event = selectable_dataframe(
                target_bundle["gender_age_view"],
                key=f"target_gender_age_table_{target_start}_{target_end}",
                allow_row_selection=True,
                use_container_width=True,
                hide_index=True,
                height=min(520, 42 + len(gender_age_raw) * 35),
            )

            st.markdown('<div class="subsection-title">성별·연령·SEG별 실적</div>', unsafe_allow_html=True)
            gender_age_seg_event = selectable_dataframe(
                target_bundle["gender_age_seg_view"],
                key=f"target_gender_age_seg_table_{target_start}_{target_end}",
                allow_row_selection=True,
                use_container_width=True,
                hide_index=True,
                height=min(620, 42 + len(gender_age_seg_raw) * 35),
            )

            selected_target = None
            selected_seg = None
            seg_rows = list(getattr(getattr(gender_age_seg_event, "selection", None), "rows", []) or [])
            age_rows = list(getattr(getattr(gender_age_event, "selection", None), "rows", []) or [])
            if seg_rows:
                selected_idx = int(seg_rows[0])
                if 0 <= selected_idx < len(gender_age_seg_raw):
                    selected_target = gender_age_seg_raw.iloc[selected_idx]
                    selected_seg = clean_identifier_value(selected_target.get("SEG", ""))
            elif age_rows:
                selected_idx = int(age_rows[0])
                if 0 <= selected_idx < len(gender_age_raw):
                    selected_target = gender_age_raw.iloc[selected_idx]

            if selected_target is not None:
                selected_gender = str(selected_target.get("성별", "")).strip()
                selected_age = clean_identifier_value(selected_target.get("연령", ""))
                target_name = f"{selected_gender} {selected_age}" + (f" SEG{selected_seg}" if selected_seg else "")
                history_view = _menu_cache_get(
                    "target_selected_history",
                    (str(target_start), str(target_end), selected_gender, selected_age, selected_seg),
                    lambda: _build_target_history_view_fast(
                        target_products, target_sends,
                        selected_gender, selected_age, selected_seg,
                    ),
                    max_entries=24,
                ).copy()

                if history_view.empty:
                    st.info("선택한 타겟의 상품 발송 이력이 없습니다.")
                else:
                    st.markdown(f'<div class="subsection-title">{target_name} 발송 이력</div>', unsafe_allow_html=True)
                    selectable_dataframe(
                        history_view,
                        key=f"target_history_{target_start}_{target_end}_{selected_gender}_{selected_age}_{selected_seg or 'ALL'}",
                        use_container_width=True,
                        hide_index=True,
                        height=min(620, 42 + len(history_view) * 35),
                    )

elif menu == "편성 프로그램":
    st.caption("🔗 현재 브라우저 주소를 그대로 공유하면 편성 프로그램 화면으로 바로 연결됩니다.")
    st.markdown('<div class="section-title">🗓️ 편성 프로그램</div>', unsafe_allow_html=True)
    st.caption(
        "발송 슬롯과 소재를 각각 입력한 뒤, 주력 상품 안에서 과거 주문금액을 우선으로 자동 편성합니다. "
        "같은 날짜의 동일 상품 중복 편성은 자동으로 제외됩니다."
    )
    if isinstance(schedule_exclusion_rules, pd.DataFrame) and not schedule_exclusion_rules.empty:
        st.caption(f"편성제외규칙 {len(schedule_exclusion_rules):,}건 적용 중 · 시트에 행을 추가한 뒤 데이터 새로고침 시 자동 반영")
    else:
        st.caption("편성제외규칙 탭이 없거나 비어 있어 기존 기본 성별 제외 규칙을 적용 중입니다.")

    tab_input, tab_result, tab_history = st.tabs([
        "① 편성 조건 입력",
        "② 자동 편성 결과",
        "③ 발송 이력 구분",
    ])

    time_options = [f"{hour:02d}:{minute:02d}" for hour in range(24) for minute in (0, 30)]
    target_options = [
        f"{age} {gender} SEG{seg}"
        for age in ["3040", "5060"]
        for gender in ["남성", "여성"]
        for seg in [1, 2, 3]
    ]

    with tab_input:
        st.markdown('<div class="subsection-title">발송 슬롯 입력</div>', unsafe_allow_html=True)
        st.caption("발송일은 달력에서 선택하고, 시간대는 00:00~23:30 범위에서 30분 단위로 설정하세요.")

        today_value = pd.Timestamp.today().normalize()
        default_slots = pd.DataFrame([
            {"발송일": today_value, "시간대": "11:30", "타겟": "5060 여성 SEG1", "상품수": 4},
            {"발송일": today_value, "시간대": "16:00", "타겟": "3040 남성 SEG1", "상품수": 4},
        ])
        if "schedule_slots" not in st.session_state:
            st.session_state.schedule_slots = default_slots

        edited_slots = st.data_editor(
            st.session_state.schedule_slots,
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            column_config={
                "발송일": st.column_config.DateColumn("발송일", format="YYYY-MM-DD", required=True),
                "시간대": st.column_config.SelectboxColumn("시간대", options=time_options, required=True),
                "타겟": st.column_config.SelectboxColumn("타겟", options=target_options, required=True),
                "상품수": st.column_config.NumberColumn("상품수", min_value=1, max_value=20, step=1, required=True),
            },
            key="schedule_slots_editor_v2",
        )
        # V4.4.86:
        # data_editor는 widget key(schedule_slots_editor_v2) 자체가 편집 상태를 유지한다.
        # 매 rerun마다 edited_slots를 다시 data 원본(session_state.schedule_slots)에 덮어쓰면
        # 편집 도중 widget state가 재초기화되어 중간 입력값이 리셋될 수 있으므로 덮어쓰지 않는다.
        # 자동편성 실행 시에는 현재 editor 반환값인 edited_slots를 그대로 사용한다.

        st.markdown('<div class="subsection-title">주력 상품 입력</div>', unsafe_allow_html=True)
        st.caption("알파코드·쇼라코드·상품명·정상가·행사가를 입력하세요. 할인율은 자동 편성 결과에서 자동 계산됩니다.")

        upload_col, paste_col = st.columns([1, 1])
        uploaded_candidates = None
        with upload_col:
            schedule_file = st.file_uploader(
                "주력 상품 엑셀/CSV 업로드",
                type=["xlsx", "xls", "csv"],
                key="schedule_candidate_upload",
            )
            if schedule_file is not None:
                try:
                    uploaded_candidates = _load_schedule_candidate_upload_cached(
                        schedule_file.getvalue(), schedule_file.name
                    )
                except Exception as exc:
                    st.error(f"상품 파일을 읽지 못했습니다: {exc}")
        with paste_col:
            st.caption("파일이 없으면 아래 표에 직접 붙여넣어도 됩니다.")

        required_candidate_cols = ["알파코드", "쇼라코드", "상품명", "정상가", "행사가"]
        if uploaded_candidates is not None:
            for col in required_candidate_cols:
                if col not in uploaded_candidates.columns:
                    uploaded_candidates[col] = ""
            st.session_state.schedule_candidates = uploaded_candidates[required_candidate_cols].copy()

        if "schedule_candidates" not in st.session_state:
            st.session_state.schedule_candidates = pd.DataFrame(
                [{c: "" for c in required_candidate_cols} for _ in range(8)]
            )

        edited_candidates = st.data_editor(
            st.session_state.schedule_candidates,
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            column_config={
                "알파코드": st.column_config.TextColumn("알파코드"),
                "쇼라코드": st.column_config.TextColumn("쇼라코드"),
                "상품명": st.column_config.TextColumn("상품명", width="large"),
                "정상가": st.column_config.NumberColumn("정상가", min_value=0, step=100),
                "행사가": st.column_config.NumberColumn("행사가", min_value=0, step=100),
            },
            key="schedule_candidates_editor",
        )
        st.session_state.schedule_candidates = edited_candidates

        candidates_calc = edited_candidates.copy()
        for col in ["정상가", "행사가"]:
            candidates_calc[col] = num(candidates_calc[col])
        normal_prices = pd.to_numeric(candidates_calc["정상가"], errors="coerce")
        sale_prices = pd.to_numeric(candidates_calc["행사가"], errors="coerce")
        discount_values = (1 - sale_prices.div(normal_prices.where(normal_prices.gt(0))))
        candidates_calc["할인율계산값"] = (
            (discount_values.mul(100).floordiv(1).div(100))
            .where(normal_prices.gt(0), pd.NA)
        )
        candidates_calc["할인율"] = candidates_calc["할인율계산값"].map(
            lambda x: f"{float(x):.0%}" if pd.notna(x) else "-"
        )
        st.session_state.schedule_candidates_calc = candidates_calc

        # 대량 상품 입력 시 number_input 변경마다 전체 앱이 rerun되면
        # 값이 앞뒤로 튀는 것처럼 보일 수 있어, 실행 옵션은 form 안에서 확정합니다.
        if "schedule_cooldown" not in st.session_state:
            st.session_state.schedule_cooldown = 0
        if "schedule_max_weekly" not in st.session_state:
            st.session_state.schedule_max_weekly = 3

        with st.form("schedule_run_options_form", clear_on_submit=False):
            c1, c2, c3 = st.columns(3)
            with c1:
                cooldown_days = st.number_input(
                    "발송 후 재편성 제한일",
                    min_value=0,
                    max_value=60,
                    step=1,
                    key="schedule_cooldown",
                )
            with c2:
                max_weekly_count = st.number_input(
                    "상품별 주간 최대 편성횟수",
                    min_value=1,
                    max_value=10,
                    step=1,
                    key="schedule_max_weekly",
                )
            with c3:
                st.metric("편성 슬롯 수", f"{len(edited_slots.dropna(how='all'))}회")

            run_schedule = st.form_submit_button(
                "🤖 매출 우선 자동 편성 실행",
                type="primary",
                use_container_width=True,
            )

        if run_schedule:
            clean_slots = edited_slots.copy().reset_index(drop=True)
            clean_slots["발송일"] = pd.to_datetime(clean_slots["발송일"], errors="coerce")
            clean_slots = clean_slots[
                clean_slots["발송일"].notna()
                & clean_slots["시간대"].astype(str).str.strip().ne("")
                & clean_slots["타겟"].astype(str).str.strip().ne("")
            ].copy()

            clean_candidates = candidates_calc.copy()
            clean_candidates = clean_candidates[
                clean_candidates["상품명"].astype(str).str.strip().ne("")
                & clean_candidates["정상가"].gt(0)
                & clean_candidates["행사가"].gt(0)
            ].copy()

            if clean_slots.empty:
                st.error("발송일·시간대·타겟이 입력된 슬롯을 1개 이상 등록해주세요.")
            elif clean_candidates.empty:
                st.error("주력 상품을 1개 이상 입력해주세요.")
            else:
                result, detail_map = build_schedule_recommendations(
                    clean_slots,
                    clean_candidates,
                    products,
                    int(cooldown_days),
                    int(max_weekly_count),
                    schedule_exclusion_rules,
                )
                st.session_state.schedule_result = result
                st.session_state.schedule_detail_map = detail_map
                st.success("자동 편성이 완료되었습니다. '② 자동 편성 결과' 탭에서 확인해주세요.")

    with tab_result:
        result = st.session_state.get("schedule_result", pd.DataFrame())
        detail_map = st.session_state.get("schedule_detail_map", {})

        if result.empty:
            st.info("먼저 '① 편성 조건 입력'에서 자동 편성을 실행해주세요.")
        else:
            st.markdown('<div class="subsection-title">전체 편성안</div>', unsafe_allow_html=True)
            result_signature = _small_dataframe_signature(result)
            result_assets = _menu_cache_get(
                "schedule_result_assets",
                (result_signature,),
                lambda: _build_schedule_result_assets(result, detail_map),
                max_entries=6,
            )
            copy_view = result_assets["copy_view"].copy()
            selectable_dataframe(
                copy_view,
                key=f"schedule_result_all_{result_signature}",
                use_container_width=True, hide_index=True,
            )

            csv_bytes = result_assets["csv_bytes"]
            d1, d2 = st.columns(2)
            with d1:
                st.download_button(
                    "📥 편성안 CSV 다운로드", data=csv_bytes,
                    file_name="MMS_자동편성안.csv", mime="text/csv", use_container_width=True,
                )
            with d2:
                st.download_button(
                    "📥 편성안 엑셀 다운로드", data=result_assets["excel_bytes"],
                    file_name="MMS_자동편성안.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                )

            st.markdown('<div class="subsection-title">슬롯별 추천 결과 및 근거</div>', unsafe_allow_html=True)
            for _schedule_group_idx, group_info in enumerate(result_assets["groups"]):
                st.markdown(f"### {group_info['label']}")
                selectable_dataframe(
                    group_info["main_view"],
                    key=f"schedule_group_{result_signature}_{_schedule_group_idx}",
                    use_container_width=True, hide_index=True,
                )

                for _schedule_item_idx, item in enumerate(group_info["items"]):
                    row = pd.Series(item["row"])
                    metrics = item["metrics"]
                    with st.expander(f"{row['상품명']} · 추천 근거 및 발송 이력"):
                        if not metrics:
                            st.info("상세 이력이 없습니다.")
                            continue
                        if metrics.get("이력여부") == "신규":
                            st.warning("과거 동일 상품 이력이 없는 신규 TEST 후보입니다.")
                            st.write(metrics.get("근거", ""))
                            continue
                        m1, m2, m3, m4 = st.columns(4)
                        m1.metric("예상 기준매출", compact_money(metrics.get("추천매출", 0)))
                        m2.metric("역대 최고매출", compact_money(metrics.get("최고매출", 0)))
                        m3.metric("최고타겟", metrics.get("최고타겟", "-"))
                        recent = metrics.get("최근발송일")
                        m4.metric("최근 발송일", pd.Timestamp(recent).strftime("%Y-%m-%d") if pd.notna(recent) else "-")
                        st.markdown("**편성 근거**")
                        st.write(
                            f"- {metrics.get('근거', '')}\n"
                            "- 과거 주문금액 우선 정렬\n"
                            "- 동일 날짜 중복 및 주간 최대횟수 조건 반영"
                        )
                        st.markdown("**타겟별 성과**")
                        target_display = item["target_display"]
                        if not target_display.empty:
                            selectable_dataframe(
                                target_display,
                                key=f"schedule_target_perf_{result_signature}_{_schedule_group_idx}_{_schedule_item_idx}",
                                use_container_width=True, hide_index=True,
                            )
                        st.markdown("**발송 이력**")
                        history_view = item["history_view"]
                        if not history_view.empty:
                            selectable_dataframe(
                                history_view,
                                key=f"schedule_item_history_{result_signature}_{_schedule_group_idx}_{_schedule_item_idx}",
                                use_container_width=True, hide_index=True,
                            )
                st.divider()

    with tab_history:
        st.markdown('<div class="subsection-title">입력 상품 발송 이력 구분</div>', unsafe_allow_html=True)
        candidates_calc = st.session_state.get("schedule_candidates_calc", pd.DataFrame())
        if candidates_calc.empty:
            st.info("먼저 '① 편성 조건 입력'에서 주력 상품을 입력해주세요.")
        else:
            history_columns = [
                "알파코드", "쇼라코드", "상품명", "정상가", "행사가", "할인율",
                "발송이력", "운영횟수", "최근발송일", "평균주문금액",
            ]
            st.caption(
                "상품이 많을 때 화면 진입만으로 전체 과거이력을 계산하지 않습니다. "
                "아래 버튼을 눌렀을 때만 발송 이력을 조회합니다."
            )

            if st.button(
                "🔎 입력 상품 발송 이력 조회",
                key="schedule_history_lookup_button",
                use_container_width=True,
            ):
                candidate_signature = _small_dataframe_signature(
                    candidates_calc,
                    ["알파코드", "쇼라코드", "상품명", "정상가", "행사가", "할인율"],
                )
                with st.spinner("입력 상품의 발송 이력을 조회하고 있습니다..."):
                    history_index = _menu_cache_get(
                        "schedule_history_index",
                        ("products", len(products)),
                        lambda: _build_schedule_history_index(products),
                        max_entries=2,
                    )
                    history_status = _menu_cache_get(
                        "schedule_history_status",
                        (candidate_signature,),
                        lambda: _build_schedule_history_status_fast(
                            candidates_calc, products, history_index
                        ),
                        max_entries=12,
                    ).copy()
                st.session_state.schedule_history_status_result = history_status
                st.session_state.schedule_history_status_signature = candidate_signature

            history_status = st.session_state.get("schedule_history_status_result", pd.DataFrame())
            if history_status is None or history_status.empty:
                st.info("발송 이력 조회 버튼을 누르면 입력 상품을 '이력 있음 / 없음'으로 구분해 표시합니다.")
            else:
                hist_tab, new_tab = st.tabs(["발송 이력 있는 상품", "발송 이력 없는 상품"])
                stored_signature = st.session_state.get("schedule_history_status_signature", "history")
                for target_tab, status in [(hist_tab, "있음"), (new_tab, "없음")]:
                    with target_tab:
                        view = history_status[history_status["발송이력"].fillna("").eq(status)].copy()
                        if view.empty:
                            st.info(f"발송 이력 {status} 상품이 없습니다.")
                        else:
                            for c in ["정상가", "행사가", "평균주문금액"]:
                                view[c] = view[c].map(format_integer_price)
                            selectable_dataframe(
                                view.rename(columns={"평균주문금액": "1회 주문금액"}),
                                key=f"schedule_history_status_{stored_signature}_{status}",
                                use_container_width=True, hide_index=True,
                            )
