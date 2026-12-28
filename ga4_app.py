# -*- coding: utf-8 -*-
"""쇼핑라운지 GA 탐색 보고서 v11.21 · 네이비 인사이트 UI · C+B 퍼널 · 구매 이벤트 자동 점검 · 7개 메뉴 유지.

Streamlit Secrets:
[service_account] json = '''서비스 계정 JSON 전체 내용'''
[ga4] property_id = '544313553'

중요: KT멤버십 속성의 쇼핑라운지 이벤트/화면 실적과 사용자 세그먼트
(사용자가 쇼핑라운지에 진입한 후 타 화면에서 발생시킨 이벤트 포함 가능)은 다릅니다.
구매금액은 주문완료 화면에 기록된 purchase 이벤트 기준입니다.
상품 수익은 상품 ID가 매칭돼도 채널 귀속 매출이 아닙니다.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import re
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
from google.oauth2 import service_account
from google.auth.transport.requests import Request as GoogleAuthRequest
from google.auth.exceptions import GoogleAuthError

st.set_page_config(page_title="쇼핑라운지 GA 탐색 보고서", page_icon="📊", layout="wide", initial_sidebar_state="expanded")

API = "https://analyticsdata.googleapis.com/v1beta"
ALPHA = "https://analyticsdata.googleapis.com/v1alpha"
SCOPE = "https://www.googleapis.com/auth/analytics.readonly"
DEFAULT_PROPERTY = "544313553"
# Verified in the KT Membership GA4 custom definitions screen (user scope).
CONFIRMED_GRADE_DIMENSION = "customUser:up_level"
LOUNGE_TITLE = "KT멤버십>쇼핑라운지"
# GA4 탐색의 「총 구매 수익」과 같은 grossPurchaseRevenue를 우선 사용합니다.
GROSS_REVENUE = "grossPurchaseRevenue"
PURCHASE_TITLE = "KT멤버십>쇼핑라운지>주문>주문완료"
MENUS = ["01 · 종합 현황", "02 · 종합 현황(표)", "03 · 고객 분석", "04 · 유입·클릭 분석", "05 · 상품·검색 분석", "06 · 기획전·화면 분석", "07 · 구매 전환 분석"]
NAV_HELP = ["주요 실적 · 고객 특성 · 인기 콘텐츠", "전체·일평균·날짜별 성과를 한눈에", "성별·연령·기기·등급·재방문·재구매", "유입 채널 · 전체 클릭 · 캠페인", "상품 상세 · 검색어 · 브랜드/카테고리", "기획전 TOP · 화면 조회 순위", "방문 → 상품 상세 → 장바구니/주문 → 구매"]
# Navigation metadata is deliberately separate from analytics logic.
# Icon tokens use Streamlit's built-in Material icons; no extra package needed.
NAV_CARDS = [
    ("종합 현황", "전체 실적 · 고객 · 인기 콘텐츠", ":material/dashboard:", "overview"),
    ("종합 현황(표)", "전체·일평균·일자별 핵심 실적표", ":material/table_chart:", "overview_table"),
    ("고객 분석", "성별 · 연령 · 재방문 · 재구매", ":material/groups:", "customers"),
    ("유입·클릭 분석", "유입 채널 · 영역별 클릭 · 캠페인", ":material/ads_click:", "traffic"),
    ("상품·검색 분석", "개별 상품 · 검색어 · 카테고리", ":material/search:", "products"),
    ("기획전·화면 분석", "기획전 인기 · 화면 조회 순위", ":material/view_carousel:", "promotions"),
    ("구매 전환 분석", "방문 → 상세 조회 → 장바구니/주문 → 구매", ":material/shopping_cart_checkout:", "conversion"),
]

BLUE, TEAL, ORANGE, LIGHT = "#294A7B", "#A8C2E8", "#D1A063", "#E9EFF7"

st.markdown("""<style>
/* Shopping Lounge GA4 · Navy Insight (flat minimal redesign, v11.21) */
:root{
 --forest:#121923;--forest2:#08172F;--green:#294A7B;--green2:#063F9A;
 --mint:#A6C2E8;--mint-soft:#E8EFF8;--line:#E3E6E9;--ink:#171F2C;
 --muted:#777D85;--canvas:#FBFBFC;--shadow:0 3px 13px rgba(29,38,52,.065);
}
html,body,[data-testid="stAppViewContainer"]{
 font-family:'Pretendard','Noto Sans KR','Apple SD Gothic Neo',sans-serif;color:var(--ink);
}
[data-testid="stAppViewContainer"]{background:#FBFBFC!important}
.block-container{max-width:1630px!important;padding:3.05rem 2.1rem 3.3rem!important}
header[data-testid="stHeader"]{background:rgba(251,251,252,.95)!important}
#MainMenu,footer{visibility:hidden}
[data-testid="stSidebarCollapseButton"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"]{visibility:visible!important;opacity:1!important;display:flex!important;pointer-events:auto!important}
[data-testid="stSidebarCollapseButton"] button{color:#FFFFFF!important}
[data-testid="stSidebarCollapsedControl"] button,[data-testid="collapsedControl"] button{color:#294A7B!important}
/* Slate-navy vertical brand area, with a subtle curved footer like the reference. */
section[data-testid="stSidebar"]{
 background:linear-gradient(156deg,#111D35 0%,#111D35 48%,#182C50 80%,#233F6B 100%)!important;
 border-right:0!important;position:relative;overflow:hidden;
}
section[data-testid="stSidebar"]::before{
 content:"";position:absolute;left:-65%;bottom:-160px;width:180%;height:310px;
 border-radius:50%;background:linear-gradient(125deg,rgba(3,46,114,.08),rgba(18,70,153,.42));
 transform:rotate(-12deg);pointer-events:none
}
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{
 padding:1.18rem .78rem 1.6rem!important;position:relative;z-index:1
}
section[data-testid="stSidebar"] *{scrollbar-color:#535F71 transparent}
.ga-brand{
 display:flex;align-items:center;gap:12px;margin:1px 5px 24px;padding:10px 6px 24px;
 border-bottom:1px solid rgba(234,243,255,.28)
}
.ga-brand-mark{width:38px;height:43px;flex:0 0 38px;display:grid;place-items:center;color:#6596D8}
.ga-brand-mark svg{width:34px;height:39px;stroke:#6B9DE1;stroke-width:1.8;fill:none;stroke-linecap:round;stroke-linejoin:round}
.ga-brand-name{font-size:.73rem;color:#EBEEF3;letter-spacing:.025em;font-weight:700;line-height:1.25}
.ga-brand-title{color:#FFFFFF;font-size:1.35rem;line-height:1.22;font-weight:890;letter-spacing:-.065em;margin-top:2px}
.ga-brand-sub{color:#B8C0CC;font-size:.71rem;font-weight:580;margin-top:5px}
.ga-sidebar-group{display:flex;justify-content:space-between;color:#8896A8;
 font-size:.64rem;letter-spacing:.11em;font-weight:800;margin:20px 11px 9px}
.ga-sidebar-count{font-variant-numeric:tabular-nums;color:#7F8D9F}
section[data-testid="stSidebar"] [class*="st-key-ga_nav_"]{
 margin:0 3px 5px;padding:2px 3px;border-radius:11px;border:1px solid transparent;
 transition:background .16s ease;
}
section[data-testid="stSidebar"] [class*="st-key-ga_nav_"]:hover{
 background:rgba(225,238,255,.085)!important;border-color:rgba(225,238,255,.08)!important
}
section[data-testid="stSidebar"] [class*="st-key-ga_nav_active_"]{
 background:linear-gradient(95deg,#294A7B,#35598D)!important;
 border:1px solid rgba(86,137,207,.23)!important;
 box-shadow:0 4px 15px rgba(0,0,0,.13)
}
section[data-testid="stSidebar"] [class*="st-key-ga_nav_"] .stButton{margin:0!important}
section[data-testid="stSidebar"] [class*="st-key-ga_nav_"] .stButton button{
 color:#D8DFE9!important;background:transparent!important;border:0!important;
 box-shadow:none!important;width:100%;min-height:43px;height:auto!important;max-height:none!important;
 padding:8px 8px!important;justify-content:flex-start;text-align:left;
 white-space:normal!important;font-size:.98rem;font-weight:710;letter-spacing:-.018em;line-height:1.35
}
section[data-testid="stSidebar"] [class*="st-key-ga_nav_"] .stButton button [data-testid="stMarkdownContainer"]{
 min-width:0;max-width:100%;white-space:normal!important;overflow-wrap:break-word;word-break:keep-all
}
section[data-testid="stSidebar"] [class*="st-key-ga_nav_active_"] .stButton button,
section[data-testid="stSidebar"] [class*="st-key-ga_nav_active_"] .stButton button *{color:#FFFFFF!important;font-weight:820!important}
section[data-testid="stSidebar"] [class*="st-key-ga_nav_"] .stButton button [data-testid="stIconMaterial"]{flex-shrink:0}
section[data-testid="stSidebar"] [class*="st-key-ga_nav_"] .stButton button:focus-visible{
 outline:2px solid #A0C2F1!important;outline-offset:2px!important
}
.ga-sidebar-divider{height:1px;background:rgba(231,240,253,.20);margin:17px 10px 14px}
.ga-sidebar-help{display:flex;gap:8px;padding:12px;border:1px solid rgba(230,238,248,.18);
 background:rgba(244,249,255,.065);border-radius:10px;margin:12px 5px;color:#BFC9D6}
.ga-sidebar-help-icon{font-size:.93rem;color:#8FB6EB}
.ga-sidebar-help-heading{color:#E9EFF6;font-size:.75rem;font-weight:780}
.ga-sidebar-help-text{color:#B5BFCC;font-size:.7rem;line-height:1.6;margin-top:2px}
.ga-connection{background:rgba(231,239,251,.075);border:1px solid rgba(231,239,251,.16);
 border-radius:9px;padding:12px;margin:12px 5px 7px}
.ga-connection-line{color:#D9E6F7;font-size:.73rem;font-weight:730}
.ga-connection-line::before{content:"";display:inline-block;width:7px;height:7px;background:#528BD8;
 border-radius:50%;margin-right:8px;vertical-align:middle}
.ga-connection-meta{color:#A6B6CB;font-size:.67rem;margin-top:5px}
section[data-testid="stSidebar"] .stButton>button:not([kind="primary"]){
 background:rgba(255,255,255,.07);color:#E6ECF3;border:1px solid rgba(232,242,255,.22)
}
section[data-testid="stSidebar"] [data-testid="stExpander"]{color:#D7E3F4}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary{color:#D7E3F4!important}
/* Head: editorial type and compact health/identity metadata. */
 .hero{padding:0 2px 13px;background:transparent;border:0;box-shadow:none;margin:0 0 6px;position:relative;padding-right:250px}
.ga-property-badge{position:absolute;right:4px;top:3px;display:flex;align-items:center;gap:7px;
 padding:8px 12px;background:#FFF;border:1px solid #DDE3EA;border-radius:10px;
 box-shadow:0 2px 9px rgba(24,41,69,.035);font-size:.72rem;color:#4E5D74;font-weight:720}
.ga-property-dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:#356EBC}
@media(max-width:760px){.hero{padding-right:2px}.ga-property-badge{display:none}}
.hero-top{display:flex;align-items:center;gap:9px;margin-bottom:4px}
.hero-eyebrow{font-size:.72rem;font-weight:780;letter-spacing:.095em;color:#465977}
.hero-menu{font-size:.68rem;font-weight:800;color:#384E70;background:#E9EFF6;
 padding:3px 9px;border-radius:30px}
.header-title{font-size:clamp(1.7rem,2.6vw,2.28rem);font-weight:900;color:#10161F;
 letter-spacing:-.055em;line-height:1.18;margin:3px 0 7px}
.header-note{font-size:.83rem;color:#60666F;line-height:1.6}
/* Toolbar: pale blue strip, one unified period control, right-hand date selectors */
[class*="st-key-ga_top_filters"]{
 background:linear-gradient(93deg,#E6EDF7,#ECF1F8)!important;
 border:1px solid #E0E8F2!important;border-radius:14px!important;
 padding:12px 18px 13px!important;margin:10px 0 20px!important;
 box-shadow:none!important
}
.ga-filter-heading{color:#172946;font-size:.91rem;font-weight:850;margin:0 0 8px}
.ga-filter-heading span{font-size:.67rem;font-weight:560;color:#7A8697;margin-left:10px}
[class*="st-key-ga_top_filters"] [data-testid="stWidgetLabel"] p,
[class*="st-key-ga_top_filters"] label{color:#4A5B75!important;font-size:.72rem!important;font-weight:730!important}
[class*="st-key-ga_top_filters"] [data-testid="stSegmentedControl"]{margin-top:7px}
[class*="st-key-ga_top_filters"] [data-testid="stSegmentedControl"]>div{border-radius:10px}
[class*="st-key-ga_top_filters"] [data-testid="stSegmentedControl"] button[aria-pressed="true"],
[class*="st-key-ga_top_filters"] [data-testid="stSegmentedControl"] button[aria-checked="true"]{
 background:#00307B!important;color:white!important;box-shadow:0 2px 6px rgba(0,38,98,.19)
}
[class*="st-key-ga_top_filters"] [data-testid="stDateInput"] input{
 border-color:#D7DEE7!important;border-radius:8px!important;color:#25344B!important;background:#FFF!important
}
[class*="st-key-ga_top_filters"] .stButton button[kind="primary"]{
 background:#294A7B!important;color:white!important;border:0!important;border-radius:9px!important;
 min-height:38px!important;font-weight:800!important
}
[class*="st-key-ga_top_filters"] [data-testid="stCheckbox"]{margin-top:5px}
[class*="st-key-ga_top_filters"] [data-testid="stExpander"]{border:0;border-top:1px solid #D7DFEA;
 border-radius:0;margin-top:6px;background:transparent}
.ga-filter-meta{font-size:.7rem;color:#52627C;margin:6px 0 0}
.ga-compare-label{font-size:.70rem;color:#6C7B90;margin:6px 0 0}
.ga-period-display{padding:9px 12px;background:#F5F8FB;border:1px solid #DAE3EF;border-radius:9px}
.ga-period-caption{font-size:.7rem;color:#758499}
.ga-period-value{font-size:.90rem;font-weight:800;color:#162E55}
/* Shared cards and legends: whitespace, low contrast outlines, subtle elevation. */
.section-title{color:#1F2939;font-size:1.05rem;font-weight:830;letter-spacing:-.025em;margin:1.35rem 0 .38rem}
[data-testid="stHeading"] h2,[data-testid="stHeading"] h3,[data-testid="stHeading"] h4{
 color:#1E2633!important;letter-spacing:-.035em
}
[data-testid="stHeading"] h2{font-size:1.27rem!important}
[data-testid="stHeading"] h3,[data-testid="stHeading"] h4{font-size:1.04rem!important}
[data-testid="stCaptionContainer"]{color:#858A91}
[data-testid="stMetric"]{background:#FFF;border:1px solid #E1E4E9;border-radius:13px;
 padding:17px 16px;min-height:111px;box-shadow:var(--shadow)}
[data-testid="stMetricLabel"] p{font-size:.78rem!important;color:#666F7C!important;font-weight:720!important}
[data-testid="stMetricValue"]>div{font-size:clamp(1.18rem,1.7vw,1.6rem)!important;font-weight:830!important;
 color:#17202F!important;white-space:normal;overflow-wrap:anywhere}
[data-testid="stMetricDelta"]{font-size:.72rem}
.kpi-overview{display:flex;flex-direction:column;gap:12px;width:100%;margin:10px 0 18px}
.kpi-overview-row{display:grid;gap:12px;align-items:stretch;min-width:0}
.kpi-overview-row.row-five{grid-template-columns:repeat(5,minmax(0,1fr))}
.kpi-overview-row.row-four{grid-template-columns:repeat(4,minmax(0,1fr))}
.kpi{display:flex;flex-direction:column;gap:6px;background:#FFF;border:1px solid #E1E5EA;
 border-radius:13px;padding:16px;box-shadow:var(--shadow);min-height:129px}
.kpi-name{font-size:.77rem;color:#677282;font-weight:670}
.kpi-value{font-size:clamp(1.1rem,1.6vw,1.68rem);font-weight:830;color:#172336}
.kpi-foot{font-size:.69rem;color:#8E959F;margin-top:auto}
.kpi-delta{font-size:.72rem;font-weight:730}.kpi-delta.up{color:#073782}.kpi-delta.down{color:#CA6457}
.insight-row{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.insight-card{background:#FFF;border:1px solid #E1E5EA;border-radius:12px;padding:15px;box-shadow:var(--shadow)}
.insight-head{font-size:.73rem;color:#717985;font-weight:680}.insight-body{color:#1E2A3C;font-size:.87rem;font-weight:670}
.device-split{display:flex;flex-direction:column;gap:9px;margin:4px 0}
.device-entry{background:#F8FAFC;border:1px solid #E5EAF0;border-radius:10px;padding:11px}
.device-title{display:flex;justify-content:space-between;font-size:.77rem;color:#283851;font-weight:700}
.device-total{font-size:.92rem;color:#1B2B44;font-weight:820}.device-note{color:#7A8696;font-size:.71rem;margin-top:5px}
.device-bar{height:6px;background:#E4E9EF;border-radius:10px;margin-top:7px;overflow:hidden}
.device-fill{height:100%;background:#294A7B;border-radius:10px}
.ga-home-kpis{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;margin:0 0 12px}
.ga-home-kpi{position:relative;display:flex;flex-direction:column;gap:7px;min-height:135px;
 background:#FFF;border:1px solid #E1E4E9;border-radius:12px;padding:12px 13px;
 box-shadow:var(--shadow);overflow:hidden}
.ga-home-kpi-top{display:flex;align-items:center;gap:10px;position:relative;z-index:1}
.ga-home-kpi-icon{width:41px;height:41px;flex:0 0 41px;background:#E8EFF8;
 border-radius:11px;display:grid;place-items:center;color:#08357B}
.ga-home-kpi-icon svg{width:25px;height:25px;stroke:#08357B;fill:none;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}
.ga-home-kpi-label{font-size:.82rem;color:#1E252F;font-weight:810;line-height:1.4}
.ga-home-kpi-value{position:relative;z-index:1;color:#11161D;font-size:clamp(1.04rem,1.63vw,1.68rem);
 font-weight:890;letter-spacing:-.045em;line-height:1.28;overflow-wrap:anywhere}
.ga-home-kpi-delta{position:relative;z-index:1;font-size:.72rem;font-weight:800;color:#00368B}
.ga-home-kpi-delta.negative{color:#C75A55}.ga-home-kpi-delta.muted{color:#8A9099;font-weight:650}
.ga-home-kpi-spark{position:absolute;bottom:26px;right:9px;width:30%;height:35px;opacity:.50}
.ga-home-kpi .ga-kpi-source{position:relative;z-index:1;font-size:.64rem;color:#9299A2;margin-top:auto}
[class*="st-key-ga_home_journey"],[class*="st-key-ga_home_trend"],[class*="st-key-ga_home_hours"],
[class*="st-key-ga_home_device"],[class*="st-key-ga_home_gender"],[class*="st-key-ga_home_rank"]{
 background:#FFF!important;border:1px solid #E1E4E9!important;border-radius:15px!important;
 padding:17px 17px 9px!important;box-shadow:var(--shadow)!important
}
.ga-panel-heading{font-size:.98rem;font-weight:850;color:#19212E;letter-spacing:-.03em;
 display:flex;align-items:center;gap:6px;margin:0 0 9px}
.ga-panel-caption{font-size:.68rem;color:#848C96;margin-top:2px}
.ga-panel-section{font-size:.73rem;color:#717C8A;margin:-2px 0 5px}

/* Overview profile distributions: labels beside data, no detached legend. */
.ga-profile-bars{display:flex;flex-direction:column;gap:6px;min-height:237px;justify-content:center;padding:4px 0;box-sizing:border-box}
.ga-profile-bar-row{display:grid;grid-template-columns:minmax(58px,26%) minmax(0,1fr) 53px;gap:7px;align-items:center;min-height:20px}
.ga-profile-bar-name{font-size:.77rem;color:#526681;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ga-profile-bar-track{height:15px;border-radius:4px;background:#E6ECF4;overflow:hidden}
.ga-profile-bar-fill{background:#7192BC;border-radius:4px;height:100%}
.ga-profile-bar-value{font-size:.78rem;font-weight:750;color:#284365;text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.ga-profile-bar-primary .ga-profile-bar-fill{background:#203D65}
.ga-profile-bar-primary .ga-profile-bar-name,.ga-profile-bar-primary .ga-profile-bar-value{font-weight:850;color:#172E50}

.ga-donut-label{display:flex;align-items:center;justify-content:space-between;gap:6px;margin:7px 0;
 color:#444E5E;font-size:.74rem}
.ga-donut-label strong{font-size:.83rem;color:#1C2739}
.ga-dot{display:inline-block;width:8px;height:8px;border-radius:100%;margin-right:7px}

/* Ranked overview panels: name above the bar, value at right. */
.ga-overview-rank-heading{font-size:.91rem;font-weight:850;color:#294A7B;margin:2px 0 9px}
.ga-overview-rank-list{display:flex;flex-direction:column;gap:4px}
.ga-overview-rank-item{display:grid;grid-template-columns:24px minmax(0,1fr);column-gap:7px;row-gap:3px;align-items:center;padding:6px 0;border-bottom:1px solid #E8EDF3}
.ga-overview-rank-item:last-child{border-bottom:0}
.ga-overview-rank-name{color:#263A56;font-size:.81rem;font-weight:670;line-height:1.3;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow-wrap:anywhere}
.ga-overview-rank-measure{grid-column:2;display:flex;align-items:center;gap:10px;min-width:0}
.ga-overview-rank-track{height:7px;flex:1;min-width:16px;background:#E6EDF6;border-radius:6px;overflow:hidden}
.ga-overview-rank-fill{background:#7394BE;height:100%;border-radius:6px}
.ga-overview-rank-item:first-child .ga-overview-rank-fill{background:#193657}
.ga-overview-rank-value{color:#294A7B;font-weight:790;font-size:.8rem;font-variant-numeric:tabular-nums;white-space:nowrap;text-align:right}

.ga-rank-row{display:grid;grid-template-columns:23px minmax(0,1.9fr) minmax(20px,.5fr) minmax(64px,auto);gap:7px;
 align-items:center;border-top:1px solid #EEF0F2;padding:9px 0}
.ga-rank-number{background:#DDE7F5;border-radius:14px;text-align:center;color:#19345F;font-weight:850;font-size:.73rem;padding:3px}
.ga-rank-title{color:#283243;font-size:.74rem;white-space:normal;overflow:hidden;text-overflow:ellipsis;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow-wrap:anywhere}
.ga-rank-bar{height:8px;background:#EAEDF0;border-radius:10px;overflow:hidden}
.ga-rank-fill{height:100%;background:linear-gradient(90deg,#336BB8,#003485);border-radius:10px}
.ga-rank-value{font-size:.72rem;color:#31425E;text-align:right;font-variant-numeric:tabular-nums;font-weight:790}
[data-testid="stDataFrame"]{border:1px solid #E4E7EB;border-radius:10px;overflow:hidden;box-shadow:none}
[data-testid="stTabs"] [data-baseweb="tab-list"]{gap:7px;border-bottom:1px solid #E5E8EC}
[data-testid="stTabs"] button[role="tab"]{color:#646D7B;font-weight:700}
[data-testid="stTabs"] button[aria-selected="true"]{color:#083479!important}
[data-testid="stSelectbox"]>div{border-radius:9px}
[data-testid="stAlert"]{border-radius:10px}
.stDownloadButton button{border-radius:9px;border-color:#C7D2E0;color:#13366E;font-weight:720}
.stDownloadButton button:hover{background:#EDF2F9;border-color:#88A5CD}
hr{border-color:#E8EBEF!important;margin:1.35rem 0}
@media(max-width:1160px){
 .block-container{padding:3.3rem 1.25rem 2.8rem!important}
 .ga-home-kpis{grid-template-columns:repeat(3,minmax(0,1fr))}
 .kpi-overview-row.row-five,.kpi-overview-row.row-four{grid-template-columns:repeat(2,minmax(0,1fr))}
}
@media(max-width:680px){
 .block-container{padding:3.3rem .78rem 2.6rem!important}
 .ga-home-kpis{grid-template-columns:1fr}
 .ga-home-kpi{min-height:120px}
 .header-title{font-size:1.63rem}
 [class*="st-key-ga_top_filters"]{padding:12px!important}
}

/* Flat UI: shared across all seven menus. */
[data-testid="stMetric"]{background:transparent!important;border:0!important;box-shadow:none!important;border-radius:0!important;padding:8px 2px!important;min-height:0!important}
.ga-home-kpi,.kpi,.insight-card,.device-entry{box-shadow:none!important;border:0!important;border-radius:0!important;background:transparent!important;min-height:0!important;padding:12px 14px!important}
.ga-home-kpi,.kpi{border-bottom:1px solid #DCE4EF!important}
.ga-home-kpi{min-height:108px!important}
[class*="st-key-ga_home_journey"],[class*="st-key-ga_home_trend"],[class*="st-key-ga_home_hours"],[class*="st-key-ga_home_device"],[class*="st-key-ga_home_gender"],[class*="st-key-ga_home_rank"]{box-shadow:none!important;border:0!important;border-top:1px solid #DCE4EF!important;border-radius:0!important;background:transparent!important;padding:12px 2px 4px!important}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p,.ga-panel-caption,.ga-panel-section,.ga-kpi-source,.kpi-foot{color:#58677B!important}
.ga-journey{display:grid;grid-template-columns:repeat(var(--steps),minmax(0,1fr));gap:0;margin:8px 0 12px}
.ga-journey-stage{text-align:center;padding:8px 12px;position:relative;min-width:0}
.ga-journey-stage+.ga-journey-stage{border-left:1px solid #DCE4EF}
.ga-journey-icon{display:grid;place-items:center;margin:0 auto 8px;width:40px;height:40px;border-radius:50%;background:#294A7B;color:white}
.ga-journey-icon svg{width:22px;height:22px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
.ga-journey-name{font-size:.83rem;font-weight:750;color:#294A7B;min-height:2.5em}
.ga-journey-value{font-size:clamp(1.1rem,2vw,1.8rem);font-weight:850;color:#111D35;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.ga-journey-meta{font-size:.76rem;color:#58677B;margin-top:4px;line-height:1.65}
.ga-journey-total{display:flex;justify-content:space-between;align-items:center;border-top:1px solid #DCE4EF;padding:10px 4px;color:#294A7B;font-weight:750}
.ga-journey-total strong{font-size:1.5rem;color:#172E50}
@media(max-width:680px){.ga-journey{grid-template-columns:repeat(2,minmax(0,1fr))}.ga-journey-stage:nth-child(odd){border-left:0}.ga-journey-stage:nth-child(n+3){border-top:1px solid #DCE4EF}}

/* Sidebar controls: support both button and wrapper test IDs. */
[data-testid="stSidebarCollapseButton"], [data-testid="stSidebarCollapseButton"] *, section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] button, section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] button * {color:#FFFFFF!important;opacity:1!important}
[data-testid="stSidebarCollapseButton"] svg, section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] button svg {fill:currentColor!important;}
[data-testid="stSidebarCollapsedControl"], [data-testid="stSidebarCollapsedControl"] *, [data-testid="collapsedControl"], [data-testid="collapsedControl"] * {color:#294A7B!important;opacity:1!important}
section[data-testid="stSidebar"] [class*="st-key-ga_nav_"] .stButton button p {font-size:.98rem!important;line-height:1.4!important}
section[data-testid="stSidebar"] [class*="st-key-ga_nav_"] .stButton button [data-testid="stIconMaterial"] {font-size:1.2rem!important}

</style>""", unsafe_allow_html=True)


CUSTOMER_FIELD_ALIASES={
    'gender': ['고객_성별','고객 성별','up_gender','up_sex','user_gender','user_sex',
               'customer_gender','customer_sex','gender','sex','성별'],
    'age': ['고객_연령대','고객 연령대','up_age','user_age','user_age_group',
            'customer_age','age_group','age','연령대','연령'],
    'grade': ['고객_등급','고객 등급','up_level','up_grade','up_membership_grade',
              'user_grade','membership_grade','membership_tier','member_grade',
              'membership_level','grade','tier','등급'],
    'login': ['고객_고객 로그인 유형','고객_로그인 유형','로그인 유형',
              'up_login_type','user_login_type','up_login','user_login',
              'login_type','login_method','auth_type','login','로그인'],
}


DISPLAY_NAMES = {
    'date':'날짜', 'hour':'시간', 'yearWeek':'주차', 'yearMonth':'월',
    'activeUsers':'방문 고객 수', 'sessions':'세션 수', 'screenPageViews':'조회수',
    'transactions':'구매 건수', 'grossPurchaseRevenue':'구매금액(원)',
    'totalPurchasers':'구매 고객 수', 'itemRevenue':'상품 수익(원) · KT멤버십 전체',
    'itemsViewed':'상품 조회 수량', 'itemsPurchased':'상품 구매 수량',
    'itemId':'상품 ID','itemName':'상품명','itemBrand':'브랜드','itemCategory':'카테고리',
    'unifiedScreenName':'화면 이름','eventCount':'이벤트 수',
    'sessionDefaultChannelGroup':'유입 채널','sessionSourceMedium':'유입 소스/매체',
    'sessionCampaignName':'캠페인명','searchTerm':'검색어','itemListName':'상품 목록명',
    'newVsReturning':'GA4 신규/재방문','operatingSystem':'운영체제',
    'userGender':'GA4 성별','userAgeBracket':'GA4 연령대',
}

def config():
    """Read a server-side credential from Streamlit Secrets (never expose to clients)."""
    try:
        block = st.secrets.get("service_account", {})
        ga4 = st.secrets.get("ga4", {})
        raw = block.get("json")
        if isinstance(raw, str):
            info = json.loads(raw.strip())
        else:
            # Also supports a TOML service-account table, without a JSON string.
            info = dict(block)
        if not isinstance(info, dict):
            return None
        if (info.get("type") != "service_account" or
                not info.get("client_email") or
                not info.get("private_key") or
                not info.get("token_uri")):
            return None
        return {"property": str(ga4.get("property_id", DEFAULT_PROPERTY)),
                "title": str(ga4.get("page_keyword", LOUNGE_TITLE)),
                "service_account_info": info,
                "first_click": {
                    "event": ga4.get("first_click_event", ""),
                    "flag_field": ga4.get("first_click_flag_field", ""),
                    "flag_value": ga4.get("first_click_flag_value", ""),
                    "verified_per_visit": ga4.get("first_click_verified_per_visit", False),
                    "home_pages": ga4.get("first_click_home_pages", []),
                }}
    except (KeyError, FileNotFoundError, TypeError, ValueError):
        return None


def active_token(cfg):
    """Generate/refresh a Google API access token server-side, per Streamlit session.

    No OAuth redirect, user sign-in, or token exposed to the browser.
    """
    info = cfg["service_account_info"]
    creds = st.session_state.get("ga4_service_credentials")
    if (creds is None or
            getattr(creds, "service_account_email", None) != info["client_email"]):
        creds = service_account.Credentials.from_service_account_info(
            info, scopes=[SCOPE])
        st.session_state["ga4_service_credentials"] = creds
        # Old OAuth token/cache is not used by this release.
        st.session_state.pop("ga4_access_token", None)
        st.session_state.pop("ga4_token_expires_at", None)
    if not creds.valid:
        creds.refresh(GoogleAuthRequest())
    return creds.token


class GAError(Exception):
    pass


@st.cache_data(ttl=600, max_entries=240, show_spinner=False)
def cached_api_request(property_id, account_email, action, method, payload_json, alpha, _token):
    """Share non-sensitive aggregated GA4 reports between viewers for ten minutes.

    The bearer token is never used as a cache key and never returned. The
    property ID and service-account email *are* included, preventing accidental
    mixing across GA4 properties or service accounts. Only successful API
    responses are cached. Expiry ensures today's figures can update.
    """
    url=f"{ALPHA if alpha else API}/properties/{property_id}"+action
    try:
        kw={"headers":{"Authorization":f"Bearer {_token}"},"timeout":35}
        if method=="POST":kw["json"]=json.loads(payload_json)
        result=requests.request(method,url,**kw)
        if not result.ok:
            try: msg=result.json().get("error",{}).get("message","요청 오류")
            except ValueError:msg=result.text[:120]
            raise GAError(f"GA4 {result.status_code}: {str(msg)[:230]}")
        return result.json()
    except requests.RequestException as exc:
        raise GAError(f"네트워크 오류: {type(exc).__name__}") from None


def api(cfg, token, action, payload=None, method="POST", alpha=False):
    """Per-session hot cache + 10-minute shared cache for repeat navigation."""
    url=f"{ALPHA if alpha else API}/properties/{cfg['property']}"+action
    payload_json=json.dumps(payload or {},sort_keys=True,ensure_ascii=False)
    cache=st.session_state.setdefault("ga4_v6_cache",OrderedDict())
    key=hashlib.sha256(json.dumps([url,method,payload_json],ensure_ascii=False).encode()).hexdigest()
    now=dt.datetime.now(dt.timezone.utc)
    if key in cache:
        stamp,saved=cache[key]
        if (now-stamp).total_seconds()<600:
            cache.move_to_end(key)
            return saved
        del cache[key]
    data=cached_api_request(str(cfg['property']),
                            str(cfg['service_account_info']['client_email']),
                            action,method,payload_json,alpha,token)
    cache[key]=(now,data)
    while len(cache)>120:cache.popitem(last=False)
    return data


def metadata(cfg,token):
    return api(cfg,token,"/metadata",method="GET")


def canonical(x):
    return re.sub(r"[\s_\-]","",str(x).casefold())


def custom_dimensions(meta):
    """Return every custom dimension advertised for this property.

    Don't rely only on customDefinition: older/variant metadata responses may
    carry an explicit custom apiName without that boolean.
    """
    return [d for d in meta.get('dimensions', []) if
            d.get('customDefinition') or str(d.get('apiName', '')).startswith(
                ('customUser:', 'customEvent:', 'customItem:'))]


def custom_field(meta, names, preferred_scope=None):
    """Find the *advertised* API field, never guess a GA4 property key.

    Search UI name and API name (including parameter suffix). The parameter
    sometimes has a usable label while uiName has been renamed in the UI.
    """
    dimensions=custom_dimensions(meta)
    lookup=[]
    for d in dimensions:
        api_name=str(d.get('apiName',''))
        labels=[str(d.get('uiName','')),api_name,
                api_name.partition(':')[2]]
        lookup.append((d, [canonical(v) for v in labels]))
    for exact in (True, False):
        for candidate in names:
            needle=canonical(candidate)
            if not needle: continue
            matches=[]
            for d,labels in lookup:
                if (any(needle == v for v in labels) if exact else
                    any(needle in v for v in labels if len(needle)>=3)):
                    matches.append(d)
            if matches:
                if preferred_scope:
                    matches.sort(key=lambda d: (
                        not str(d.get('apiName','')).startswith(preferred_scope+':'),
                        str(d.get('apiName',''))))
                return matches[0]['apiName']
    return None


def available_meta(meta, field):
    return any(x.get("apiName")==field for x in meta.get("dimensions",[])+meta.get("metrics",[]))


def field_health(meta):
    # Availability in metadata only; presence of populated rows requires testing.
    groups={
       "기본 이용": ["activeUsers","screenPageViews","newUsers","userEngagementDuration"],
       "시간대별": ["date","hour","screenPageViews"],
       "구매": [GROSS_REVENUE,"transactions","totalPurchasers"],
       "상품": ["itemId","itemName","itemBrand","itemsViewed","itemsCheckedOut","itemsPurchased","itemRevenue"],
       "유입": ["sessionDefaultChannelGroup","sessionSourceMedium"],
    }
    return {name:all(available_meta(meta,f) for f in fields) for name,fields in groups.items()}


def customer_role_tags(meta, api_name):
    """Classify obvious names, to prevent age values being shown as gender."""
    item=next((d for d in custom_dimensions(meta)
               if d.get('apiName')==api_name), {})
    suffix=str(api_name).partition(':')[2]
    names=(suffix, str(item.get('uiName','')))
    joined=' '.join(names).casefold()
    parts=set(re.split(r'[^a-z0-9가-힣]+',joined))
    compact=canonical(suffix)
    tags=set()
    if ('연령' in joined or '나이' in joined or
        parts.intersection({'age','ages','agegroup','agebracket'}) or
        compact in {'upage','userage','customerage','custage','memberage'}):
        tags.add('age')
    if ('성별' in joined or parts.intersection({'gender','sex','gendergroup'}) or
        compact in {'upgender','upsex','usergender','usersex',
                    'customergender','customersex','custgender','custsex'}):
        tags.add('gender')
    if ('등급' in joined or parts.intersection({'grade','tier','membershiptier',
                                            'membershipgrade','membershiplevel'}) or
        compact in {'uplevel','upgrade','upmembershipgrade','usergrade','membergrade'}):
        tags.add('grade')
    if ('로그인' in joined or parts.intersection({'login','logintype','loginmethod',
                                              'authtype','authmethod','signin'}) or
        compact in {'uplogin','uplogintype','userlogintype','userlogin'}):
        tags.add('login')
    return tags


def customer_field(meta, role):
    """Resolve advertised membership labels; never map age to gender.

    Custom event dimensions are permitted when correctly labeled, but unlike
    customUser dimensions they may only be present on certain events.
    """
    all_choices=[d for d in custom_dimensions(meta)
                 if str(d.get('apiName','')).startswith(('customUser:','customEvent:'))]
    matches=[]
    for item in all_choices:
        name=str(item.get('apiName',''))
        tags=customer_role_tags(meta,name)
        if tags != {role}:
            continue
        names=[item.get('uiName',''),name.partition(':')[2],name]
        if any(canonical(alias)==canonical(label)
               for alias in CUSTOMER_FIELD_ALIASES[role] for label in names):
            matches.append(name)
    if not matches:
        # Do not guess from an unrelated field with a similar substring.
        return None
    # The exploration screenshot identifies the exact membership dimension.
    if role=='grade':
        exact={str(d.get('apiName')) for d in all_choices
               if canonical(d.get('uiName',''))==canonical('고객_등급')}
        matches.sort(key=lambda x:(0 if x in exact else 1,0 if x.startswith('customUser:') else 1,x))
    else:
        matches.sort(key=lambda x:(0 if x.startswith('customUser:') else 1,x))
    return matches[0]


def info_fields(meta):
    d={'page1': ['페이지_1Depth','페이지 1Depth','페이지 1뎁스'],
       'coupon': ['주문 쿠폰','주문_쿠폰','order_coupon'],
       'evt_page': ['이벤트_페이지','이벤트 페이지'],
       'evt_area': ['이벤트_영역','이벤트 영역'],
       'evt_label': ['이벤트_라벨','이벤트 라벨']}
    fields={key:custom_field(meta,names,preferred_scope='customEvent')
            for key,names in d.items()}
    for role in ('gender','age','grade','login'):
        fields[role]=customer_field(meta,role)
    return fields


def admin_custom_dimensions(cfg, token):
    """Read registered dimensions; optional Admin API may be disabled.

    The Admin list is for *diagnosis*, not direct runReport names. Only a field
    advertised in Data API metadata is allowed for the report query.
    """
    url=("https://analyticsadmin.googleapis.com/v1beta/properties/"
         +str(cfg['property'])+"/customDimensions")
    store=st.session_state.setdefault('ga4_v63_admin_cache',{})
    now=dt.datetime.now(dt.timezone.utc)
    key=str(cfg['property'])
    cached=store.get(key)
    if cached and (now-cached[0]).total_seconds()<300:
        return cached[1],cached[2]
    result=[]
    next_page=None
    try:
        for _ in range(5):
            params={'pageSize':200}
            if next_page:params['pageToken']=next_page
            resp=requests.get(url, headers={'Authorization':f'Bearer {token}'},
                              params=params,timeout=18)
            if not resp.ok:
                try: msg=resp.json().get('error',{}).get('message','')
                except ValueError:msg='요청 실패'
                status=(f'Google Analytics Admin API HTTP {resp.status_code}: '
                        +str(msg)[:170])
                store[key]=(now,None,status)
                return None,status
            doc=resp.json()
            result.extend(doc.get('customDimensions',[]))
            next_page=doc.get('nextPageToken')
            if not next_page:break
        store[key]=(now,result,None)
        return result,None
    except requests.RequestException as exc:
        reason='Admin API 연결 오류: '+type(exc).__name__
        store[key]=(now,None,reason)
        return None,reason


def scope_api_name(d):
    scope=str(d.get('scope',''))
    prefix={'USER':'customUser','EVENT':'customEvent','ITEM':'customItem'}.get(scope)
    param=str(d.get('parameterName',''))
    return f'{prefix}:{param}' if prefix and param else ''


def available_custom_labels(meta):
    ds=custom_dimensions(meta)
    labels={}
    for d in ds:
        api_name=d.get('apiName','')
        if api_name:
            ui=str(d.get('uiName') or '(표시 이름 없음)')
            labels[api_name]=f"{ui}  |  {api_name}"
    return labels


def customer_field_mapping_ui(meta,fields):
    """Do not allow a gender/age/grade/login cross-map, including stale picks."""
    labels=available_custom_labels(meta)
    customer_keys=[('gender','성별'),('age','연령'),('grade','멤버십 등급'),
                   ('login','로그인 유형')]
    detected=[]
    for key,title in customer_keys:
        session_key='v63_map_'+key
        current=st.session_state.get(session_key,'')
        roles=customer_role_tags(meta,current) if current in labels else set()
        if current and (current not in labels or (roles and key not in roles)):
            # This is run *before* the widget is instantiated, so Streamlit
            # allows the stale selection to be cleared safely.
            st.session_state[session_key]=''
            detected.append(f'{title} → {current}')
            current=''
        if fields.get(key):
            tags=customer_role_tags(meta,fields[key])
            if tags and key not in tags:
                detected.append(f'{title} → {fields[key]}')
                fields[key]=None

    missing=[(key,title) for key,title in customer_keys if not fields.get(key)]
    has_picks=any(st.session_state.get('v63_map_'+key) for key,_ in customer_keys)
    if not missing and not has_picks and not detected:
        return
    with st.expander('🔎 고객 특성 필드 연결 · 측정기준 확인',expanded=bool(missing or detected)):
        if detected:
            st.warning('잘못된 고객 정보 연결을 자동 해제했습니다: '+', '.join(detected)
                       +'. 성별에는 연령 필드를 사용할 수 없습니다.')
        st.caption('회원 정보에 맞는 GA4 항목만 연결합니다. 회원 정보가 없을 때 다른 데이터로 대신하지 않습니다.')
        show_other=st.checkbox('이름이 불분명한 맞춤 필드도 표시',value=False,
                               key='v64_show_ambiguous_user_fields',
                               help='연령·성별처럼 다른 항목임이 분명한 필드는 계속 제외합니다.')
        left,right=st.columns(2)
        for index,(key,title) in enumerate(customer_keys):
            with (left if index%2==0 else right):
                allowed=[]
                for api_name in labels:
                    if not api_name.startswith(('customUser:','customEvent:')):
                        continue
                    tags=customer_role_tags(meta,api_name)
                    if tags=={key} or (show_other and not tags):
                        allowed.append(api_name)
                allowed=sorted(allowed,key=lambda v:labels[v].casefold())
                options=['']+allowed
                current=st.session_state.get('v63_map_'+key,'')
                if current not in options:
                    st.session_state['v63_map_'+key]=''
                    current=''
                selected=st.selectbox(
                    title, options,index=options.index(current),
                    format_func=lambda x:'자동 검색 사용' if not x else labels[x],
                    key='v63_map_'+key,
                    help='성별에는 성별 필드, 연령에는 연령 필드만 선택할 수 있습니다.')
                if selected:
                    tags=customer_role_tags(meta,selected)
                    if tags and key not in tags:
                        st.error('다른 항목의 측정기준입니다. 연결하지 않았어요.')
                        fields[key]=None
                    else:
                        fields[key]=selected
                elif fields.get(key):
                    st.caption('자동 연결: '+str(fields[key]))
                elif not allowed:
                    st.caption('연결할 수 있는 회원 정보 항목이 없습니다. 아래 데이터 진단을 확인해 주세요.')
                else:
                    st.caption('자동 연결된 항목이 없습니다. 목록에서 알맞은 항목을 선택해 주세요.')
        assigned=[(k,fields.get(k)) for k,_ in customer_keys if fields.get(k)]
        duplicates={v for _,v in assigned if sum(a==v for _,a in assigned)>1}
        if duplicates:
            for key,title in customer_keys:
                if fields.get(key) in duplicates:
                    fields[key]=None
            st.error('한 GA4 항목을 여러 고객 정보에 중복 연결할 수 없습니다. 각 항목을 다시 선택해 주세요.')
        st.caption('고객 정보가 해당 행동에 기록되어 있어야 집계할 수 있습니다. 기록이 없으면 다른 값으로 대신하지 않습니다.')


def f_eq(field,value):
    return {"filter":{"fieldName":field,"stringFilter":{"matchType":"EXACT","value":value}}}


def f_contains(field,value):
    return {"filter":{"fieldName":field,"stringFilter":{"matchType":"CONTAINS","value":value,"caseSensitive":False}}}


def f_regex(field,value):
    return {"filter":{"fieldName":field,"stringFilter":{"matchType":"FULL_REGEXP","value":value,"caseSensitive":False}}}


def f_and(*args):
    parts=[x for x in args if x]
    if not parts:return None
    return parts[0] if len(parts)==1 else {"andGroup":{"expressions":parts}}


def f_not(x):return {"notExpression":x}


def report_payload(start,end,dimensions,metrics,filters=None,limit=250,sort=None,offset=0):
    req={"dateRanges":[{"startDate":str(start),"endDate":str(end)}],
         "dimensions":[{"name":d} for d in dimensions],"metrics":[{"name":m} for m in metrics],
         "limit":str(limit),"offset":str(offset),"keepEmptyRows":False}
    if filters:req["dimensionFilter"]=filters
    if sort:req["orderBys"]=[{"metric":{"metricName":sort},"desc":True}]
    return req


def report(cfg,token,start,end,dimensions,metrics,filters=None,limit=250,sort=None,offset=0):
    req=report_payload(start,end,dimensions,metrics,filters,limit,sort,offset)
    return api(cfg,token,":runReport",req)


def batch_reports(cfg,token,requests_list):
    """Retrieve up to five independent runReport payloads in one network call.

    A batch failure falls back to ordinary per-report calls; does not turn
    incompatible dimensions or missing fields into zero observations.
    """
    if not 1 <= len(requests_list) <= 5:raise ValueError('batch requests must be 1–5')
    try:
        response=api(cfg,token,":batchRunReports",{"requests":requests_list})
        reports=response.get('reports',[])
        if len(reports)!=len(requests_list):return None
        return [frame(item) for item in reports]
    except (GAError,ValueError,TypeError,KeyError):
        return None


def frame(raw):
    """Convert a GA4 report without failing on repeated header names.

    A column label can occur more than once in an API subreport. Selecting
    df[label] in that case produces a DataFrame rather than the 1-D Series
    expected by pd.to_numeric. Preserve the first metric's public name and
    rename later occurrences instead of crashing the whole dashboard.
    """
    ds=[x.get("name", "") for x in raw.get("dimensionHeaders", [])]
    ms=[x.get("name", "") for x in raw.get("metricHeaders", [])]
    original=ds+ms
    used=set()
    columns=[]
    for position,name in enumerate(original):
        label=name or f"unnamed_{position}"
        if label in used:
            index=2
            while f"{label}__{index}" in used:
                index+=1
            label=f"{label}__{index}"
        used.add(label)
        columns.append(label)
    rows=[]
    for entry in raw.get("rows", []):
        vals=([v.get("value", "") for v in entry.get("dimensionValues", [])]
              +[v.get("value", "") for v in entry.get("metricValues", [])])
        rows.append((vals+[""]*len(columns))[:len(columns)])
    df=pd.DataFrame(rows, columns=columns)
    for position in range(len(ds),len(columns)):
        field=columns[position]
        df[field]=pd.to_numeric(df[field],errors="coerce").fillna(0)
    return df


def query(cfg,token,start,end,dimensions,metrics,filters=None,limit=250,sort=None):
    raw=report(cfg,token,start,end,dimensions,metrics,filters,limit,sort)
    return frame(raw),raw


def safe_query(*args,show_error=True,**kwargs):
    try: return query(*args,**kwargs)
    except GAError as exc:
        if show_error: st.warning(f"이 보고서는 조회할 수 없어요. {exc}")
        return None,None


def one(df,metric):
    return None if df is None or df.empty or metric not in df else float(df.iloc[0][metric])


def quality(raw):
    if not raw:return
    meta=raw.get("metadata",{})
    messages=[]
    if meta.get("subjectToThresholding"): messages.append("개인정보 보호 임계값 적용")
    if meta.get("dataLossFromOtherRow"): messages.append("(other) 행 병합 발생")
    if raw.get("rowCount",0)>len(raw.get("rows",[])):messages.append(f"일부 행만 표시 ({len(raw.get('rows',[])):,}/{raw.get('rowCount',0):,})")
    if messages: st.caption("⚠️ "+" · ".join(messages))


def shop_filter():
    return f_contains("unifiedScreenName",LOUNGE_TITLE)


def order_filter():
    return f_and(f_contains("unifiedScreenName",PURCHASE_TITLE),f_eq("eventName","purchase"))


def human_number(x):
    """Visible counts: grouping commas, no fractional digits."""
    try:
        return '—' if x is None or pd.isna(x) else f'{float(x):,.0f}'
    except (TypeError, ValueError):
        return '—'


def krw(x):
    """Display the full won amount (no abbreviated, decimal 억/만원)."""
    try:
        return '조회 불가' if x is None or pd.isna(x) else f'{float(x):,.0f}원'
    except (TypeError, ValueError):
        return '조회 불가'


def whole_percent(points, signed=False):
    """Percentage points for presentation; nonzero sub-0.5 is not shown as 0%."""
    try:
        if points is None or pd.isna(points):return '—'
        n=float(points)
    except (ValueError, TypeError):return '—'
    sign='+' if signed and n>0 else '-' if n<0 else ''
    if n==0:return '0%'
    if abs(n)<0.5:return f'{sign}<1%'
    return f'{n:+.0f}%' if signed else f'{n:.0f}%'


def number_columns(df):
    """Presentation-only number format; identifiers remain text and numeric data stay numeric."""
    if df is None or df.empty:return {}
    cfg={}
    for name in df.columns:
        if pd.api.types.is_numeric_dtype(df[name]) and not pd.api.types.is_bool_dtype(df[name]):
            is_pct='(%)' in str(name) or str(name).endswith('%')
            cfg[name]=st.column_config.NumberColumn(
                format='%.0f%%' if is_pct else '%,.0f',
                alignment='right')
    return cfg


def show_dataframe(df, **kwargs):
    """Consistent comma-separated, zero-decimal numbers in every displayed table."""
    return st.dataframe(df, column_config=number_columns(df), **kwargs)


def engagement(x):
    if x is None or pd.isna(x):return "—"
    s=round(float(x))
    return f"{s//60}분 {s%60:02d}초" if s>=60 else f"{s}초"


def heading(title,desc=""):
    st.markdown(f'<div class="section-title">{html.escape(title)}</div>',unsafe_allow_html=True)
    if desc:st.caption(desc)


def table(df,key,height=330):
    if df is None or df.empty:
        st.info("선택 기간에 표시할 데이터가 없습니다.")
        return
    show_dataframe(df,hide_index=True,use_container_width=True,height=height)
    a,b=st.columns(2)
    with a:
        st.download_button("엑셀 다운로드",excel_bytes(df),file_name=f"{key}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key=f"x_{key}",use_container_width=True)
    with b:
        st.download_button("CSV 다운로드",df.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"{key}.csv",mime="text/csv",key=f"c_{key}",use_container_width=True)


def excel_bytes(df):
    import io
    buffer=io.BytesIO()
    with pd.ExcelWriter(buffer,engine="xlsxwriter",engine_kwargs={"options":{"strings_to_formulas":False,"strings_to_urls":False}}) as writer:
        df.to_excel(writer,sheet_name="분석 결과",index=False)
        ws=writer.sheets["분석 결과"]
        head_format=writer.book.add_format({'bold':True,'bg_color':'#EAF0FC',
                                            'font_color':'#253B5A','valign':'vcenter',
                                            'bottom':1,'bottom_color':'#CAD9EF'})
        integer_format=writer.book.add_format({'num_format':'#,##0','align':'right'})
        percent_format=writer.book.add_format({'num_format':'0"%"','align':'right'})
        for idx,col in enumerate(df.columns):
            ws.write(0,idx,str(col),head_format)
            try:max_len=int(df[col].astype(str).str.len().clip(upper=44).max())
            except (TypeError,ValueError):max_len=14
            width=min(48,max(15,max_len+3,len(str(col))+3))
            if pd.api.types.is_numeric_dtype(df[col]) and not pd.api.types.is_bool_dtype(df[col]):
                fmt=percent_format if '(%)' in str(col) or str(col).endswith('%') else integer_format
                width=max(width,18)
                ws.set_column(idx,idx,width,fmt)
            else:
                ws.set_column(idx,idx,width)
        ws.set_row(0,24)
        ws.freeze_panes(1,0)
        ws.autofilter(0,0,len(df),len(df.columns)-1)
    return buffer.getvalue()


def bar(df,label,value,h=295,n=12):
    if df is None or df.empty:st.info("조회된 데이터가 없어요.");return
    values=df.head(n).iloc[::-1].copy()
    original=values[label].fillna("(미설정)").astype(str)
    short=original.map(lambda x:x if len(x)<=24 else x[:22]+"…")
    fig=go.Figure(go.Bar(x=values[value],y=short,customdata=original,orientation="h",marker_color=BLUE,
                         text=values[value].map(lambda x:f"{x:,.0f}"),textposition="auto",
                         hovertemplate="%{customdata}<br>%{x:,.0f}<extra></extra>"))
    fig.update_layout(height=h,margin=dict(l=3,r=8,t=7,b=5),showlegend=False,
                      xaxis=dict(showgrid=True,gridcolor="#ECF0F7",tickformat=',.0f'),yaxis=dict(tickfont=dict(size=11,color='#566881')), 
                      plot_bgcolor="white",paper_bgcolor="white",font=dict(family="Arial, sans-serif",color="#5D708C"))
    st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})


def trend_plot(df,metric,period,widget_key):
    if df is None or df.empty:
        st.info("선택 기간의 추이 데이터가 없어요.")
        return None
    field={"일별":"date","주별":"yearWeek","월별":"yearMonth"}[period]
    if field not in df or metric not in df:
        st.warning("차트에 필요한 항목을 찾지 못했어요.")
        return None
    if period=="일별": labels=pd.to_datetime(df[field],format="%Y%m%d",errors="coerce").dt.strftime("%m/%d")
    elif period=="주별":labels=df[field].astype(str).str.slice(0,4)+"-"+df[field].astype(str).str.slice(4)+"주"
    else:labels=df[field].astype(str).str.slice(0,4)+"."+df[field].astype(str).str.slice(4)
    show_numbers=len(df)<=16
    fig=go.Figure(go.Scatter(x=labels,y=df[metric],mode="lines+markers+text" if show_numbers else "lines+markers",
        line=dict(color=BLUE,width=2.8),marker=dict(size=7),
        text=[f"{x:,.0f}" for x in df[metric]] if show_numbers else None,
        textposition="top center",textfont=dict(size=9,color="#687c9c"),
        customdata=df[field],hovertemplate="%{x}<br>%{y:,.0f}<extra></extra>"))
    fig.update_layout(height=300,margin=dict(l=4,r=12,t=28,b=10),clickmode="event+select",
        xaxis=dict(showgrid=False,tickfont=dict(size=10)),
        yaxis=dict(showgrid=True,gridcolor="#EDF1F7",tickformat=",.0f"),plot_bgcolor="white",paper_bgcolor="white",font=dict(color="#536782"))
    try:
        event=st.plotly_chart(fig,key=widget_key,use_container_width=True,on_select="rerun",
                              selection_mode="points",config={"displayModeBar":False})
        points=event.selection.points if event and hasattr(event,"selection") else []
        if points and period=="일별":
            x=points[0].get("customdata")
            if isinstance(x,(list,tuple)):x=x[0]
            return str(x) if x else None
    except TypeError: # old Streamlit
        st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})
    return None


def previous_period(start,end):
    length=(end-start).days+1
    last=start-dt.timedelta(days=1)
    return last-dt.timedelta(days=length-1),last


def change_ratio(current,previous):
    if current is None or previous is None or previous<=0:return None
    return (current-previous)/previous*100


def empty_label(v):
    return str(v) in ('', '(not set)', '(other)', 'None', 'nan')


def purchase_summary(cfg,token,start,end):
    # Google Analytics UI `총 구매 수익` is grossPurchaseRevenue, not purchaseRevenue.
    df,_=safe_query(cfg,token,start,end,[],[GROSS_REVENUE,"transactions","totalPurchasers"],order_filter(),show_error=False)
    if df is None:return {}
    return {k:one(df,k) for k in [GROSS_REVENUE,"transactions","totalPurchasers"]}


def lounge_summary(cfg,token,start,end):
    df,_=safe_query(cfg,token,start,end,[],["activeUsers","screenPageViews","sessions","userEngagementDuration","newUsers"],shop_filter(),show_error=False)
    if df is None:return {}
    return {k:one(df,k) for k in ["activeUsers","screenPageViews","sessions","userEngagementDuration","newUsers"]}


def overview_summary_pair(cfg,token,start,end,previous=None):
    """Fetch 2/4 summary reports in one API call, with safe fallback."""
    periods=[(start,end)]+([previous] if previous else [])
    visits=['activeUsers','screenPageViews','sessions','userEngagementDuration','newUsers']
    purchases=[GROSS_REVENUE,'transactions','totalPurchasers']
    reports=[]
    for s,e in periods:
        reports.append(report_payload(s,e,[],visits,shop_filter()))
        reports.append(report_payload(s,e,[],purchases,order_filter()))
    groups=batch_reports(cfg,token,reports)
    if groups is None:
        result=[]
        for s,e in periods:
            result.append((lounge_summary(cfg,token,s,e),purchase_summary(cfg,token,s,e)))
        return result
    return [({k:one(groups[2*i],k) for k in visits},
             {k:one(groups[2*i+1],k) for k in purchases})
            for i in range(len(periods))]


def returning_summary(cfg,token,start,end):
    df,_=safe_query(cfg,token,start,end,["newVsReturning"],["activeUsers"],shop_filter(),show_error=False)
    if df is None or df.empty:return None
    z=df[df["newVsReturning"].astype(str).str.lower().isin(["returning","established"])]
    return float(z["activeUsers"].sum()) if not z.empty else None


def funnel(cfg,token,start,end,field):
    """Closed funnel: lounge screen_view -> purchase recorded on order-complete screen."""
    if field:
        first={'andGroup':{'expressions':[
            {'funnelEventFilter':{'eventName':'screen_view'}},
            {'funnelFieldFilter':{'fieldName':field,'stringFilter':{'matchType':'EXACT','value':LOUNGE_TITLE}}}
        ]}}
    else:
        first={'andGroup':{'expressions':[
            {'funnelEventFilter':{'eventName':'screen_view'}},
            {'funnelFieldFilter':{'fieldName':'unifiedScreenName',
                'stringFilter':{'matchType':'CONTAINS','value':LOUNGE_TITLE}}}
        ]}}
    second={'andGroup':{'expressions':[
        {'funnelEventFilter':{'eventName':'purchase'}},
        {'funnelFieldFilter':{'fieldName':'unifiedScreenName',
            'stringFilter':{'matchType':'CONTAINS','value':PURCHASE_TITLE}}}
    ]}}
    body={'dateRanges':[{'startDate':str(start),'endDate':str(end)}],
          'funnel':{'isOpenFunnel':False,'steps':[
              {'name':'쇼핑라운지 진입','filterExpression':first},
              {'name':'주문완료 구매','filterExpression':second}]},'limit':'10'}
    try:
        data=api(cfg,token,':runFunnelReport',body,alpha=True)
        for section in ('funnelVisualization','funnelTable'):
            part=data.get(section) or {}
            metrics=[x.get('name') for x in part.get('metricHeaders',[])]
            dims=[x.get('name') for x in part.get('dimensionHeaders',[])]
            if 'activeUsers' not in metrics or 'funnelStepName' not in dims:continue
            mi=metrics.index('activeUsers');di=dims.index('funnelStepName')
            found={}
            for row in part.get('rows',[]):
                dvals=row.get('dimensionValues',[]);mvals=row.get('metricValues',[])
                if di>=len(dvals) or mi>=len(mvals):continue
                label=dvals[di].get('value','')
                try:number=float(mvals[mi].get('value',''))
                except (ValueError,TypeError):continue
                if label.startswith('1.') or '쇼핑라운지 진입' in label:found[1]=number
                elif label.startswith('2.') or '주문완료 구매' in label:found[2]=number
            if 1 in found and found[1]>0:return found[1],found.get(2,0.0)
    except (GAError,TypeError,ValueError,KeyError,IndexError):pass
    return None


def privacy_aggregate(df, metric, minimum=10):
    """Suppress small demographic cohorts in public dashboard and exports.

    Do not leak raw cohort counts through the chart, dataframe or XLSX.
    """
    df=df.copy()
    if metric in df.columns:
        df[metric]=pd.to_numeric(df[metric],errors='coerce')
        df.loc[df[metric]<minimum,metric]=float('nan')
    return df


def page_class(title):
    s=str(title)
    if ">기획전>" in s:return "기획전"
    if ">상품>상품상세>" in s:return "상품 상세"
    for match, name in [("장바구니","장바구니"),("쿠폰","쿠폰"),("검색","검색"),("주문","주문"),("마이","마이"),("메인","메인"),("베스트","베스트")]:
        if match in s:return name
    return "기타"


def page_data(cfg,token,start,end):
    df,raw=safe_query(cfg,token,start,end,["unifiedScreenName"],["screenPageViews","activeUsers"],shop_filter(),limit=8000,sort="screenPageViews")
    if df is not None and not df.empty:df["페이지 유형"]=df["unifiedScreenName"].apply(page_class)
    return df,raw


def promotion_id(title):
    s=str(title)
    found=re.search(r">기획전>(\d{4,})",s)
    return found.group(1) if found else ""


def shop_item_ids(cfg,token,start,end):
    # IDs observed in lounge item detail screens. This is not a user/session revenue attribution.
    df,raw=page_data(cfg,token,start,end)
    if df is None or df.empty:return set(),raw
    p=df[df["페이지 유형"]=="상품 상세"]
    codes=p["unifiedScreenName"].str.extract(r">상품상세>(\d{6,})",expand=False).dropna()
    return set(codes.astype(str)),raw


def fetch_items_all(cfg,token,start,end,max_rows=30000):
    dims=['itemId','itemName']
    measures=['itemsViewed','itemsPurchased','itemRevenue']
    chunks=[]
    offset=0
    count=None
    try:
        while offset<max_rows:
            batch=report(cfg,token,start,end,dims,measures,limit=5000,
                         sort='itemsViewed',offset=offset)
            df=frame(batch)
            if df.empty:break
            chunks.append(df)
            count=int(batch.get('rowCount',offset+len(df)))
            offset+=len(df)
            if count<=offset:break
        if not chunks:return pd.DataFrame(columns=dims+measures),False
        result=pd.concat(chunks,ignore_index=True)
        return result,(count is not None and count>offset)
    except GAError as exc:
        st.warning('상품 원본 목록 조회 실패: '+str(exc))
        return None,False


def merged_product_catalog(cfg,token,start,end):
    screens,raw=page_data(cfg,token,start,end)
    if screens is None:return None,False
    detail=screens[screens['페이지 유형']=='상품 상세'].copy()
    detail['상품 ID']=detail['unifiedScreenName'].astype(str).str.extract(r'>상품상세>(\d{6,})',expand=False)
    detail=detail.dropna(subset=['상품 ID'])
    summary=detail.groupby('상품 ID',as_index=False).agg({'screenPageViews':'sum',
                                                        'activeUsers':'sum'})
    # Same item may be split into multiple screen names; total activeUsers
    # by screen is not deduplicated across multiple screen-title variants.
    summary=summary.rename(columns={'screenPageViews':'상세 화면 조회수',
                                    'activeUsers':'상세 화면별 고객 수 합계(중복 가능)'})
    items,truncated=fetch_items_all(cfg,token,start,end)
    if items is None:return None,truncated
    items=items[~items['itemId'].astype(str).map(empty_label)].copy()
    # An item name can change. Choose the top-viewed name per ID and aggregate metrics.
    items=items.sort_values('itemsViewed',ascending=False)
    name=items.drop_duplicates('itemId')[['itemId','itemName']]
    amounts=items.groupby('itemId',as_index=False)[['itemsViewed','itemsPurchased','itemRevenue']].sum()
    items=name.merge(amounts,on='itemId',how='left').rename(columns={'itemId':'상품 ID','itemName':'상품명',
               'itemsViewed':'전체 속성 상품 조회 수량',
               'itemsPurchased':'전체 속성 구매 수량',
               'itemRevenue':'전체 속성 상품 수익'})
    result=summary.merge(items,on='상품 ID',how='outer',indicator=True)
    result['상품명']=result['상품명'].fillna('(상품명 미수집)')
    result['식별 출처']=result['_merge'].map({'both':'상세 화면+상품 이벤트',
                                          'left_only':'쇼핑라운지 상세 화면',
                                          'right_only':'전체 속성 상품 이벤트'})
    result=result.drop(columns='_merge').sort_values(
        ['상세 화면 조회수','전체 속성 상품 조회 수량'],ascending=False,na_position='last')
    return result.reset_index(drop=True),truncated


def _ga_preset_dates(mode, today=None):
    """Date ranges for the actual top toolbar, in Korea Standard Time."""
    today=today or dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    yesterday=today-dt.timedelta(days=1)
    if mode=='최근 7일':return yesterday-dt.timedelta(days=6),yesterday
    if mode=='최근 30일':return yesterday-dt.timedelta(days=29),yesterday
    if mode=='최근 90일':return yesterday-dt.timedelta(days=89),yesterday
    if mode=='어제':return yesterday,yesterday
    if mode=='오늘':return today,today
    if mode=='이번 달':return today.replace(day=1),today
    if mode=='지난 달':
        first=today.replace(day=1)
        last=first-dt.timedelta(days=1)
        return last.replace(day=1),last
    return yesterday-dt.timedelta(days=29),yesterday


def _ga_sync_quick_dates():
    mode=st.session_state.get('ga_period_mode_v11','최근 30일')
    if mode!='직접 설정':
        start,end=_ga_preset_dates(mode)
        st.session_state['ga_draft_start_v11']=start
        st.session_state['ga_draft_end_v11']=end


def _ga_mark_custom_dates():
    # A date-control callback executes before the segmented control is rendered.
    st.session_state['ga_period_mode_v11']='직접 설정'


def _ga_sync_extra_dates():
    mode=st.session_state.get('ga_extra_mode_v11','선택 안 함')
    if mode!='선택 안 함':
        start,end=_ga_preset_dates(mode)
        st.session_state['ga_draft_start_v11']=start
        st.session_state['ga_draft_end_v11']=end
        st.session_state['ga_period_mode_v11']='직접 설정'


def choose_dates():
    """Persistent period toolbar above every menu; fetch only applied dates.

    Presets fill editable dates; clicking Apply changes the active GA4 query
    period across all seven menus. The comparison selection is persistent.
    """
    today=dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    if 'ga_period_mode_v11' not in st.session_state:
        old=st.session_state.get('v6_preset','30일')
        old_modes={'30일':'최근 30일','7일':'최근 7일','90일':'최근 90일',
                   '직접 선택':'직접 설정','오늘':'오늘','어제':'어제'}
        mode=old_modes.get(old,'최근 30일')
        st.session_state['ga_period_mode_v11']=(mode if mode in
            ('최근 30일','최근 7일','이번 달','지난 달','직접 설정') else '직접 설정')
        start,end=_ga_preset_dates(mode,today)
        st.session_state['ga_draft_start_v11']=start
        st.session_state['ga_draft_end_v11']=end
        st.session_state['ga_active_period_v11']=(start,end)
    if 'ga_active_period_v11' not in st.session_state:
        st.session_state['ga_active_period_v11']=(st.session_state['ga_draft_start_v11'],
                                                st.session_state['ga_draft_end_v11'])
    with st.container(key='ga_top_filters'):
        st.markdown('<div class="ga-filter-heading">▣ 분석 기간'
                    '<span>모든 메뉴에 동일하게 적용</span></div>',unsafe_allow_html=True)
        quick,start_col,end_col,apply_col=st.columns([3.9,1.35,1.35,.75],gap='small',vertical_alignment='bottom')
        with quick:
            st.segmented_control('기간 바로가기',
                ['최근 30일','최근 7일','이번 달','지난 달','직접 설정'],
                key='ga_period_mode_v11',on_change=_ga_sync_quick_dates)
        with start_col:
            draft_start=st.date_input('시작일',key='ga_draft_start_v11',
                max_value=today,format='YYYY.MM.DD',on_change=_ga_mark_custom_dates)
        with end_col:
            draft_end=st.date_input('종료일',key='ga_draft_end_v11',
                max_value=today,format='YYYY.MM.DD',on_change=_ga_mark_custom_dates)
        with apply_col:
            apply=st.button('적용',type='primary',key='ga_apply_date_v11',use_container_width=True)
        if apply:
            if draft_start>draft_end:
                st.warning('시작일이 종료일보다 늦어요. 날짜를 다시 선택해 주세요.')
            else:
                st.session_state['ga_active_period_v11']=(draft_start,draft_end)
        start,end=st.session_state['ga_active_period_v11']
        if (draft_start,draft_end)!=(start,end):
            st.markdown('<div class="ga-filter-meta">기간을 변경했어요. 「적용」을 누르면 분석 결과에 반영됩니다.</div>',
                        unsafe_allow_html=True)
        more,compare_area=st.columns([2.2,2.8],gap='medium')
        with more:
            with st.expander('더 많은 기간 · 비교 설정',expanded=False):
                st.selectbox('다른 빠른 기간',
                    ['선택 안 함','최근 90일','어제','오늘'],
                    key='ga_extra_mode_v11',on_change=_ga_sync_extra_dates)
                st.caption('다른 기간을 선택한 후 상단 「적용」 버튼을 눌러 반영해 주세요.')
        with compare_area:
            compare=st.checkbox('이전 기간과 비교',value=True,key='ga4_compare_v6')
        if compare:
            basis=st.session_state.get('ga4_compare_basis_v6','직전 동일 기간')
            with st.expander('비교 기간 상세',expanded=False):
                basis=st.selectbox('비교 기준',
                    ['직전 동일 기간','전월 같은 날짜','비교 기간 직접 지정'],
                    key='ga4_compare_basis_v6')
                if basis=='비교 기간 직접 지정':
                    previous=previous_period(start,end)
                    chosen=st.date_input('비교 기간 선택',previous,max_value=today,
                                         format='YYYY.MM.DD',key='ga4_compare_custom_v6')
                    if isinstance(chosen,(tuple,list)) and len(chosen)==2:
                        prior_start,prior_end=chosen
                    else:prior_start,prior_end=previous
                elif basis=='전월 같은 날짜':
                    from dateutil.relativedelta import relativedelta
                    prior_start=start-relativedelta(months=1)
                    prior_end=end-relativedelta(months=1)
                else:prior_start,prior_end=previous_period(start,end)
            if basis=='직전 동일 기간':prior_start,prior_end=previous_period(start,end)
            elif basis=='전월 같은 날짜':
                from dateutil.relativedelta import relativedelta
                prior_start=start-relativedelta(months=1)
                prior_end=end-relativedelta(months=1)
            if prior_start>prior_end:prior_start,prior_end=prior_end,prior_start
            st.session_state['ga4_compare_dates_v6']=(prior_start,prior_end)
            st.markdown(f'<div class="ga-compare-label">현재 조회 · {start:%Y.%m.%d} ~ {end:%Y.%m.%d}'
                        f' &nbsp; | &nbsp; 비교 · {prior_start:%Y.%m.%d} ~ {prior_end:%Y.%m.%d}'
                        '</div>',unsafe_allow_html=True)
            if (prior_end-prior_start).days!=(end-start).days:
                st.caption('비교 기간의 일수가 다르면 실적 증감에도 기간 차이가 반영됩니다.')
        else:
            st.session_state.pop('ga4_compare_dates_v6',None)
            st.markdown(f'<div class="ga-filter-meta">현재 조회 · {start:%Y.%m.%d} ~ {end:%Y.%m.%d}</div>',
                        unsafe_allow_html=True)
        st.caption(f'적용된 분석 기간: {(end-start).days+1:,}일 · 한국 시간 기준 · 최근 10분 이내 조회 결과를 재사용할 수 있습니다.')
        if end==today:
            st.caption('오늘의 실적은 아직 집계 중이므로 일부 수치가 늦게 반영될 수 있습니다.')
    return start,end


def nice_table(df):
    if df is None: return None
    out=df.copy()
    return out.rename(columns={key:label for key,label in DISPLAY_NAMES.items() if key in out.columns})


def scoped_raw_report(title, df, key, source='', note='', max_height=350):
    """Always-visible table at the *bottom* of the current menu.

    dataframe search/filter is applied to display AND downloads; a clear count
    is always shown.  No hard-coded head(10) in raw rows.
    """
    st.markdown('**'+title+'**')
    if source: st.caption('집계 기준 · '+source)
    if df is None:
        st.info('데이터를 가져오지 못했습니다. 실적이 0이라는 뜻은 아닙니다.')
        return
    if df.empty:
        st.info('선택 기간에 표시할 데이터가 없습니다.')
        return
    clean=nice_table(df).copy().reset_index(drop=True)
    # Remove technical private fields accidentally left by any future data source.
    for col in list(clean.columns):
        if str(col).lower() in ('private_key','client_secret','user_id','user_pseudo_id'):
            clean=clean.drop(columns=[col])
    term=st.text_input(f'{title} 내 검색',key=f'raw_filter_{key}',placeholder='상품명·기획전·쿠폰명 등 검색 (선택)')
    if term.strip():
        mask=clean.astype(str).apply(lambda column:column.str.contains(re.escape(term.strip()),case=False,na=False)).any(axis=1)
        clean=clean[mask]
    st.caption(f'표시된 상세 행 **{len(clean):,}개** / 조회된 전체 행 **{len(df):,}개**'
               +(' · '+note if note else ''))
    show_dataframe(clean, hide_index=True, use_container_width=True,
                 height=min(max_height, max(180, 38*min(len(clean)+1,9))))
    col1,col2=st.columns(2)
    with col1:
        st.download_button('엑셀 다운로드',excel_bytes(clean),
            file_name=f'쇼핑라운지_{key}.xlsx',
            mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            key=f'raw_x_{key}', use_container_width=True)
    with col2:
        st.download_button('CSV 다운로드',clean.to_csv(index=False).encode('utf-8-sig'),
            file_name=f'쇼핑라운지_{key}.csv',mime='text/csv',
            key=f'raw_csv_{key}',use_container_width=True)


def raw_query(cfg,token,start,end,dimensions,metrics,filters=None,limit=20000,sort=None):
    """Pagination, all returned rows until a safe cap; API errors remain None.

    A precise rowCount allows users to spot incomplete reports. Avoid
    displaying a false 0 when a report fails.
    """
    frames=[]
    offset=0
    count=0
    while offset < limit:
        try:
            raw=report(cfg,token,start,end,dimensions,metrics,filters,
                       limit=min(5000,limit-offset),sort=sort,offset=offset)
        except GAError:
            return None, None
        current=frame(raw)
        count=int(raw.get('rowCount',len(current)+offset) or 0)
        if current.empty:break
        frames.append(current)
        offset+=len(current)
        if offset>=count:break
    if not frames:
        return pd.DataFrame(columns=dimensions+metrics), '0개 행'
    return pd.concat(frames,ignore_index=True), ('일부만 조회됨' if count>offset else '전체 행 조회됨')


def safe_demographic(cfg,token,start,end,meta,fields,kind,scope_filter,tag):
    """Return independently sourced cohorts, without custom/Google fallback."""
    rows=[]
    sources=[('KT멤버십 회원 정보', fields.get('gender' if kind=='성별' else 'age')),
             ('GA4 인구통계', 'userGender' if kind=='성별' else 'userAgeBracket')]
    for label,dimension in sources:
        if not dimension or not available_meta(meta,dimension):continue
        df,raw=safe_query(cfg,token,start,end,[dimension],['activeUsers'],
                          scope_filter,limit=100,show_error=False)
        if df is None or df.empty:continue
        display=df.rename(columns={dimension:kind,'activeUsers':'활성 사용자 수'})
        if kind=='성별':
            vals=display[kind].astype(str).str.strip()
            nonempty=vals[~vals.isin(['','(not set)','unknown','(other)'])]
            if not nonempty.empty and nonempty.str.fullmatch(r'\d{1,3}(?:대|세)?').mean()>.5:
                continue
        display=privacy_aggregate(display,'활성 사용자 수')
        display.insert(0,'정보 출처',label)
        rows.append(display)
    if rows:return pd.concat(rows,ignore_index=True)
    return None


def show_brief_demographic(df,kind):
    if df is None or df.empty:
        st.caption(kind+' 정보: 조회 가능한 데이터가 없습니다.')
        return
    for source, group in df.groupby('정보 출처',sort=False):
        non_private=group.dropna(subset=['활성 사용자 수']).sort_values('활성 사용자 수',ascending=False)
        if non_private.empty:continue
        st.caption(source+' · '+kind)
        bar(non_private,kind,'활성 사용자 수',h=205,n=6)


def normalize_os_breakdown(raw):
    """For two-device overview only; never infer that OS users are deduplicated.

    Keep other OS rows in the original raw table, not in the two-device denominator.
    A missing Android/iOS row is unknown, not automatically zero.
    """
    required={'operatingSystem','activeUsers','sessions'}
    if raw is None or raw.empty or not required.issubset(raw.columns):
        return None
    df=raw[list(required)].copy()
    df['운영체제']=df['operatingSystem'].fillna('').astype(str).str.strip().str.lower().map(
        {'android':'Android','ios':'iOS'})
    df=df[df['운영체제'].notna()].copy()
    if df.empty:return None
    for metric in ['activeUsers','sessions']:
        df[metric]=pd.to_numeric(df[metric],errors='coerce')
    summary=df.groupby('운영체제',as_index=False)[['activeUsers','sessions']].sum(min_count=1)
    denom=summary['activeUsers'].clip(lower=0).sum(min_count=1)
    summary['비중(%)']=(summary['activeUsers']/denom*100) if pd.notna(denom) and denom>0 else float('nan')
    return summary


def show_os_overview(os_data):
    st.markdown('**기기별 이용 · Android / iOS**')
    summary=normalize_os_breakdown(os_data)
    if summary is None:
        st.caption('Android·iOS 이용 고객 수를 확인할 수 없습니다. 아래 상세 데이터를 확인해 주세요.')
        return
    entries=[]
    for os_name in ['Android','iOS']:
        sub=summary[summary['운영체제']==os_name]
        if sub.empty:continue
        row=sub.iloc[0]
        people=row['activeUsers']
        sessions=row['sessions']
        pct=row['비중(%)']
        label=f'{int(round(people)):,}명' if pd.notna(people) else '조회 불가'
        sessions_label=f'{int(round(sessions)):,}회' if pd.notna(sessions) else '조회 불가'
        portion=float(max(0,min(100,pct))) if pd.notna(pct) else 0
        percent=whole_percent(pct) if pd.notna(pct) else '산출 불가'
        entries.append(
            '<div class="device-entry">'
            f'<div class="device-title"><span>{os_name}</span><span class="device-total">{label}</span></div>'
            f'<div class="device-note">세션 {sessions_label} · OS 비중 {percent}</div>'
            f'<div class="device-bar"><div class="device-fill" style="width:{portion:.1f}%"></div></div>'
            '</div>')
    st.markdown('<div class="device-split">'+''.join(entries)+'</div>',unsafe_allow_html=True)
    st.caption('쇼핑라운지 이용 고객 기준. Android와 iOS 고객 수의 합계로 비중을 계산하며 두 기기를 모두 사용한 고객은 중복될 수 있습니다.')



# ====================== v10: six practical analysis menus ======================
# Public shared dashboard: grouped counts below 10 are suppressed, including their revenue.
# GA4 Data API runReport returns aggregated rows, NOT ordered user/session event histories.

VISIT_FILTER = f_and(shop_filter(), f_eq('eventName', 'screen_view'))
MISSING = {'', '(not set)', '(other)', '(unknown)', 'unknown', '(data not available)'}


def field_is_available(meta, *names):
    return all(available_meta(meta, name) for name in names)


def simple_notice(message):
    st.info(message)


def kpi_four(items):
    cols = st.columns(4, gap='small')
    for col, (label, number, unit, note) in zip(cols, items):
        value = (krw(number) if unit == '원' else
                 whole_percent(100*number) if unit == '비율' and number is not None else
                 human_number(number) if number is not None else '확인 필요')
        with col:
            st.metric(label, value, help=note)


def stat_ratio(a, b):
    try:
        return float(a)/float(b) if a is not None and b is not None and float(b)>0 else None
    except (ValueError,TypeError,ZeroDivisionError):
        return None


def category_safe(df, kind='성별'):
    if df is None or df.empty or kind not in df: return df
    check = df[kind].astype(str).str.strip().str.lower()
    known = check[~check.isin(MISSING)]
    if known.empty:return df
    if kind=='성별' and known.str.fullmatch(r'\d{1,3}(대|세)?').mean()>0.5:
        st.error('성별 항목에 연령 정보가 연결되어 표시하지 않습니다.')
        return None
    if kind=='연령' and known.isin({'male','female','남성','여성','남','여'}).mean()>0.5:
        st.error('연령 항목에 성별 정보가 연결되어 표시하지 않습니다.')
        return None
    return df


def cohort_by_dimension(cfg, token, start, end, dim, label, source):
    """Separate independently scoped queries. Purchase may lack the dimension.

    A ratio of these two cohorts would not establish a shared visitor cohort,
    so do NOT calculate a customer-specific conversion rate here.
    """
    v, vr = safe_query(cfg,token,start,end,[dim],['activeUsers'],VISIT_FILTER,
                       limit=120,sort='activeUsers',show_error=False)
    if v is None or v.empty:
        return None
    v = v.rename(columns={dim:'분류','activeUsers':'방문 고객 수'})
    p, pr = safe_query(cfg,token,start,end,[dim],['totalPurchasers',GROSS_REVENUE],
                       order_filter(),limit=120,sort=GROSS_REVENUE,show_error=False)
    if p is not None:
        p = p.rename(columns={dim:'분류','totalPurchasers':'구매 고객 수',
                              GROSS_REVENUE:'구매금액(원)'})
        result=v.merge(p,on='분류',how='outer')
    else:
        result=v.copy()
        result['구매 고객 수']=float('nan')
        result['구매금액(원)']=float('nan')
    result['정보 출처']=source
    result['구분']=label
    result=category_safe(result.rename(columns={'분류':label}),label)
    if result is None:return None
    result=result.rename(columns={label:'분류'})
    # Preserve the full observed denominator before censoring small cohorts;
    # otherwise the remaining share is incorrectly inflated.
    valid=pd.to_numeric(result['방문 고객 수'],errors='coerce').fillna(0).sum()
    result['방문 비중(%)']=(result['방문 고객 수']/valid*100) if valid>0 else float('nan')
    # A tiny group must not be disclosed through its revenue, either count or share.
    private=(pd.to_numeric(result['방문 고객 수'],errors='coerce')<10)
    private|=(pd.to_numeric(result['구매 고객 수'],errors='coerce')<10)
    result.loc[private,['방문 고객 수','구매 고객 수','구매금액(원)','방문 비중(%)']]=float('nan')
    return result[['정보 출처','구분','분류','방문 고객 수','구매 고객 수','구매금액(원)','방문 비중(%)']]


def _grade_candidates(meta,fields):
    """Only try registered custom dimensions with confirmed grade names."""
    found=[]
    exact=canonical('고객_등급')
    aliases={canonical(x) for x in CUSTOMER_FIELD_ALIASES['grade']}
    for d in custom_dimensions(meta):
        name=str(d.get('apiName',''))
        if not name.startswith(('customUser:','customEvent:')):continue
        ui=canonical(d.get('uiName',''))
        suffix=canonical(name.partition(':')[2].split('[')[0])
        tags=customer_role_tags(meta,name)
        if ui==exact or ((ui in aliases or suffix in aliases) and tags=={'grade'}):
            found.append((name,ui==exact))
    found.sort(key=lambda t:(not t[1],not t[0].startswith('customUser:'),t[0]))
    names=[n for n,_ in found]
    configured=fields.get('grade')
    if configured and configured in names and configured!=names[0]:
        # Prefer the exact exploration UI label over generic aliases.
        if configured in [n for n,ex in found if ex]:
            names.remove(configured);names.insert(0,configured)
    return names


def _grade_known(value):
    text=str(value).strip().casefold()
    return text in {'vip','vvip','white','silver','gold','일반','일반회원','일반 회원','화이트','실버','골드'}


def grade_uv_report(cfg,token,start,end,meta,fields):
    """Grade dimension and metrics, with strictly lounge-scoped alternatives."""
    # The actual configured user property was supplied by the user (GA4 custom
    # definitions). Do not let an incomplete/stale metadata listing block the
    # read-only report. Pin this known mapping only to the confirmed property.
    confirmed=str(cfg.get('property',''))==DEFAULT_PROPERTY
    candidates=[CONFIRMED_GRADE_DIMENSION] if confirmed else _grade_candidates(meta,fields)
    if confirmed:fields['grade']=CONFIRMED_GRADE_DIMENSION
    if not candidates:
        return None,None,'GA4에서 고객_등급 맞춤 측정기준을 찾지 못했습니다. 관리자용 필드 진단에서 등급 연결을 확인해 주세요.'
    if not field_is_available(meta,'activeUsers'):
        return None,None,'GA4 활성 사용자 항목을 조회할 수 없습니다.'
    have_total=field_is_available(meta,'totalUsers')
    scopes=[(VISIT_FILTER,'쇼핑라운지 화면 방문 고객 기준'),
            (shop_filter(),'쇼핑라운지 화면에서 기록된 전체 이벤트의 활성 사용자 기준')]
    page1=fields.get('page1')
    if page1 and available_meta(meta,page1):
        scopes.append((f_eq(page1,LOUNGE_TITLE),'쇼핑라운지 1Depth에서 기록된 활성 사용자 기준'))
    saw_report=False
    for flt,scope_note in scopes:
        for grade in candidates:
            metrics=['totalUsers','activeUsers'] if have_total else ['activeUsers']
            data,raw=safe_query(cfg,token,start,end,[grade],metrics,flt,limit=200,sort='activeUsers',show_error=False)
            # Some event-scoped definitions are incompatible with a combined report.
            if data is None and have_total:
                metrics=['activeUsers']
                data,raw=safe_query(cfg,token,start,end,[grade],metrics,flt,limit=200,sort='activeUsers',show_error=False)
            if data is None:continue
            saw_report=True
            if data.empty or not {grade,'activeUsers'}.issubset(data.columns):continue
            counts=pd.to_numeric(data['activeUsers'],errors='coerce')
            if not (data[grade].map(_grade_known)&counts.gt(0)).any():continue
            data=data.rename(columns={grade:'멤버십 등급','totalUsers':'총 사용자','activeUsers':'활성 사용자'}).copy()
            data['활성 사용자']=pd.to_numeric(data['활성 사용자'],errors='coerce')
            if '총 사용자' not in data:data['총 사용자']=float('nan')
            else:data['총 사용자']=pd.to_numeric(data['총 사용자'],errors='coerce')
            private=data['활성 사용자'].lt(10)|data['활성 사용자'].isna()|data['총 사용자'].lt(10)
            data.loc[private,['총 사용자','활성 사용자']]=float('nan')
            totals,_=safe_query(cfg,token,start,end,[],['totalUsers','activeUsers'] if have_total else ['activeUsers'],flt,limit=1,show_error=False)
            if totals is None and have_total:
                totals,_=safe_query(cfg,token,start,end,[],['activeUsers'],flt,limit=1,show_error=False)
            total={k:one(totals,k) for k in ['totalUsers','activeUsers']} if totals is not None and not totals.empty else None
            note=scope_note+'. 한 고객이 여러 등급에 포함될 수 있습니다. 10명 미만은 비공개입니다.'
            if 'totalUsers' not in metrics:note+=' · 총 사용자 수는 확인 불가'
            quality=(raw or {}).get('metadata',{})
            if int((raw or {}).get('rowCount',0) or 0)>len(data) or quality.get('subjectToThresholding') or quality.get('dataLossFromOtherRow'):
                note+=' · GA4 일부 데이터 제한 또는 합산 적용'
            fields['grade']=grade
            return data[['멤버십 등급','총 사용자','활성 사용자']],total,note
    if saw_report:
        return None,None,'선택 기간의 쇼핑라운지 이벤트에 VIP·VVIP 등 확인 가능한 고객 등급 값이 없습니다. KT멤버십 전체 수치로 대체하지 않았습니다.'
    if confirmed:
        return None,None,'확인된 고객_등급(up_level)을 직접 조회했으나 GA4 API가 결과를 반환하지 않았습니다. 속성 및 조회 권한을 확인해 주세요.'
    return None,None,'고객_등급은 등록되어 있으나 쇼핑라운지 조건과 함께 조회할 수 없습니다. 관리자용 필드 진단을 확인해 주세요.'

def profile_table(cfg,token,start,end,meta,fields,kind):
    found=[]
    field=fields.get('gender' if kind=='성별' else 'age')
    if field and available_meta(meta,field):
        a=cohort_by_dimension(cfg,token,start,end,field,kind,'KT멤버십 회원 정보')
        if a is not None:found.append(a)
    ga4='userGender' if kind=='성별' else 'userAgeBracket'
    if available_meta(meta,ga4):
        a=cohort_by_dimension(cfg,token,start,end,ga4,kind,'GA4 추정 인구통계')
        if a is not None:found.append(a)
    return pd.concat(found,ignore_index=True) if found else None


def os_profile(cfg,token,start,end):
    return cohort_by_dimension(cfg,token,start,end,'operatingSystem','운영체제','운영체제')


def print_compact_table(title,df,n=7):
    st.markdown(f'**{title}**')
    if df is None or df.empty:
        st.caption('조회 가능한 값이 없습니다.')
    else:
        show_dataframe(df.head(n),hide_index=True,use_container_width=True,height=260)


def source_note(message):
    st.caption('집계 기준 · '+message)


def full_data_tabs(entries,start,end,key,show_header=True):
    """Display exactly one of the full-detail tables; avoid eager XLSX for all tabs."""
    if show_header:
        st.divider()
        st.markdown('### 전체 상세 데이터')
    st.caption('선택 기간의 집계 데이터를 확인하고 엑셀로 다운로드할 수 있습니다. 개인별 이용 기록은 포함하지 않습니다.')
    if not entries:
        st.info('조회된 상세표가 없습니다.');return
    names=[str(x[0]) for x in entries]
    chosen=(st.segmented_control('전체 데이터 탭', names, default=names[0],
                                  key=('v1115_raw_tab_' if key=='overview' else 'v10_raw_tab_')+key) or names[0])
    ix=names.index(chosen)
    _,df,note,*extra=entries[ix]
    scoped_raw_report(chosen,df,f'v10_{key}_{ix}_{start}_{end}',source=note,
                      note=extra[0] if extra else '')


def optional_report(cfg,token,start,end,meta,dims,metrics,filter_,limit=1000,sort=None):
    if not field_is_available(meta,*(dims+metrics)):
        return None
    df,_=safe_query(cfg,token,start,end,dims,metrics,filter_,limit=limit,sort=sort,show_error=False)
    return df


def profile_summary(cfg,token,start,end,meta,fields):
    gender=profile_table(cfg,token,start,end,meta,fields,'성별')
    age=profile_table(cfg,token,start,end,meta,fields,'연령')
    operating=os_profile(cfg,token,start,end) if field_is_available(meta,'operatingSystem') else None
    return gender,age,operating


def daily_merge(cfg,token,start,end,meta,period='일별'):
    dim={'일별':'date','주별':'yearWeek','월별':'yearMonth'}[period]
    metrics_visit=['activeUsers','sessions','screenPageViews']
    metrics_sale=['totalPurchasers','transactions',GROSS_REVENUE]
    if not field_is_available(meta,dim,*(metrics_visit+metrics_sale)):
        return None
    grouped=batch_reports(cfg,token,[
        report_payload(start,end,[dim],metrics_visit,VISIT_FILTER,limit=1200),
        report_payload(start,end,[dim],metrics_sale,order_filter(),limit=1200)
    ])
    if grouped is not None:
        visits,sales=grouped
    else:
        visits=optional_report(cfg,token,start,end,meta,[dim],metrics_visit,VISIT_FILTER,limit=1200)
        sales=optional_report(cfg,token,start,end,meta,[dim],metrics_sale,order_filter(),limit=1200)
    if visits is not None and sales is not None:
        result=visits.merge(sales,on=dim,how='outer').sort_values(dim)
        return result
    return None



def render_overview_device_donut(operating):
    """Real OS counts, not a reconstructed GA4-user denominator.

    A user on Android and iOS may appear in both categories. Unknown and
    suppressed values are not inferred. This chart is presentation only.
    """
    st.markdown('#### 기기별 이용 비중')
    if operating is None or operating.empty:
        st.info('Android / iOS 이용 데이터를 조회할 수 없습니다.')
        return
    required={'분류','방문 고객 수'}
    if not required.issubset(operating.columns):
        st.info('운영체제별 이용 수치를 확인할 수 없습니다.')
        return
    frame=operating[['분류','방문 고객 수']].copy()
    frame['분류']=frame['분류'].astype(str).str.strip()
    frame['방문 고객 수']=pd.to_numeric(frame['방문 고객 수'],errors='coerce')
    frame=frame[frame['분류'].str.lower().isin(['android','ios'])]
    frame=frame.dropna(subset=['방문 고객 수'])
    frame=frame[frame['방문 고객 수']>0]
    if frame.empty:
        st.info('Android / iOS의 공개 가능한 수치가 없습니다.')
        return
    frame['os_key']=frame['분류'].str.lower()
    frame=frame.groupby('os_key',as_index=False)['방문 고객 수'].sum()
    frame['운영체제']=frame['os_key'].map({'android':'Android','ios':'iOS'})
    colors=[BLUE if name=='Android' else '#91BEFA' for name in frame['운영체제']]
    fig=go.Figure(go.Pie(
        labels=frame['운영체제'],values=frame['방문 고객 수'],hole=.69,
        sort=False,textinfo='none',marker=dict(colors=colors,line=dict(color='#FFFFFF',width=3)),
        hovertemplate='%{label}<br>%{value:,.0f}명 · %{percent}<extra></extra>'
    ))
    fig.update_layout(
        height=273,margin=dict(l=3,r=3,t=4,b=0),
        paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
        showlegend=True,legend=dict(orientation='h',x=.5,xanchor='center',y=-.03,
                                    font=dict(color='#506786',size=12)),
        annotations=[dict(text='Android / iOS<br>이용 비중',x=.5,y=.5,
                          font=dict(color='#315178',size=12),showarrow=False)]
    )
    st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False})
    st.caption('Android와 iOS 고객 수의 합계를 기준으로 계산했으며, 두 기기를 이용한 고객은 중복될 수 있습니다.')


# ─── v11.2 / Real-data Navy Insight home dashboard ─────────────────────

_GA_KPI_ICON={
 'users':'<circle cx="9" cy="8" r="3"/><path d="M3 21v-2a6 6 0 0 1 12 0v2"/><path d="M17 4a3 3 0 0 1 0 6m2 11v-2a5 5 0 0 0-3-4.58"/>',
 'coins':'<ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v5c0 1.7 3.6 3 8 3s8-1.3 8-3V6"/><path d="M4 11v5c0 1.7 3.6 3 8 3s8-1.3 8-3v-5"/>',
 'cart':'<circle cx="9" cy="21" r="1"/><circle cx="20" cy="21" r="1"/><path d="M1 2h3l3 13h13l3-10H5"/>',
 'ratio':'<path d="m19 5-14 14"/><circle cx="6" cy="6" r="2"/><circle cx="18" cy="18" r="2"/>',
}


def _ga_sparkline(series, uid):
    """SVG from actual daily aggregates only; absent series stays absent."""
    if series is None:return ''
    vals=pd.to_numeric(pd.Series(series),errors='coerce').dropna().to_list()
    if len(vals)<2:return ''
    lo,hi=min(vals),max(vals)
    span=hi-lo or max(abs(hi),1.0)*0.15
    coords=[(3+94*i/(len(vals)-1),43-32*(v-lo)/span) for i,v in enumerate(vals)]
    path=' '.join(('M' if i==0 else 'L')+f'{x:.2f},{y:.2f}' for i,(x,y) in enumerate(coords))
    area=path+' L97,47 L3,47 Z'
    gid='ga_sp_'+uid
    return (f'<svg class="ga-home-kpi-spark" viewBox="0 0 100 50" aria-hidden="true" preserveAspectRatio="none">'
            f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0%" stop-color="#638EC9" stop-opacity=".38"/>'
            '<stop offset="100%" stop-color="#E8F0FA" stop-opacity=".05"/>'
            '</linearGradient></defs>'
            f'<path d="{area}" fill="url(#{gid})"/><path d="{path}" stroke="#0846A7" '
            'stroke-width="2.3" stroke-linejoin="round" stroke-linecap="round" fill="none"/></svg>')


def _ga_metric_tile(label,value,icon,note,delta=None,series=None,uid='one'):
    paths=_GA_KPI_ICON.get(icon,'')
    visual=_ga_sparkline(series,uid)
    if delta is None: delta_label='집계 기준 확인' if value=='조회 불가' else ''
    else: delta_label=('▲ ' if delta>=0 else '▼ ')+whole_percent(abs(delta))+' (이전 기간 대비)'
    tone='muted' if delta is None else 'negative' if delta<0 else ''
    return ('<div class="ga-home-kpi">'
            '<div class="ga-home-kpi-top"><div class="ga-home-kpi-icon">'
            f'<svg viewBox="0 0 24 24" aria-hidden="true">{paths}</svg></div>'
            f'<div class="ga-home-kpi-label">{html.escape(label)}</div></div>'
            f'<div class="ga-home-kpi-value">{html.escape(str(value))}</div>'
            f'<div class="ga-home-kpi-delta {tone}">{html.escape(delta_label)}</div>'
            f'{visual}'
            f'<div class="ga-kpi-source">{html.escape(note)}</div></div>')


def _ga_daily_chart(base):
    if base is None or base.empty or 'date' not in base:
        st.info('일별 방문·구매 실적을 조회할 수 없습니다.');return
    frame=base.sort_values('date').copy()
    if not {'activeUsers','transactions'}.issubset(frame.columns):
        st.info('일별 방문 또는 구매 지표가 없습니다.');return
    dates=pd.to_datetime(frame['date'],format='%Y%m%d',errors='coerce')
    frame=frame[dates.notna()].copy()
    if frame.empty:st.info('표시할 일별 값이 없습니다.');return
    x=pd.to_datetime(frame['date'],format='%Y%m%d').dt.strftime('%m.%d')
    fig=go.Figure()
    fig.add_bar(x=x,y=frame['activeUsers'],name='방문 고객 수',marker_color='#A8C2E8',opacity=.92,
                hovertemplate='%{x}<br>방문 고객 %{y:,.0f}명<extra></extra>')
    fig.add_scatter(x=x,y=frame['transactions'],name='구매 건수',mode='lines+markers',yaxis='y2',
        line=dict(color='#294A7B',width=2.7),marker=dict(size=5,color='#FFF',line=dict(width=2,color='#294A7B')),
        hovertemplate='%{x}<br>구매 건수 %{y:,.0f}건<extra></extra>')
    fig.update_layout(height=293,margin=dict(l=4,r=8,t=18,b=10),
        paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
        legend=dict(orientation='h',x=1,y=1.17,xanchor='right',font=dict(size=10,color='#50617B')),
        xaxis=dict(showgrid=False,nticks=8,tickfont=dict(size=10,color='#7B838E'),tickangle=0),
        yaxis=dict(showgrid=True,gridcolor='#EFF1F3',zeroline=False,range=[0,None],
            tickfont=dict(size=10,color='#838A93'),tickformat=',.0f',title=dict(text='방문 고객 (명)',font=dict(size=10,color='#808791'))),
        yaxis2=dict(overlaying='y',side='right',showgrid=False,zeroline=False,
            tickfont=dict(size=10,color='#294A7B'),tickformat=',.0f',title=dict(text='구매 (건)',font=dict(size=10,color='#294A7B'))),
        bargap=.34,font=dict(family='Arial, sans-serif',color='#394354'))
    st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False})
    st.caption('방문 고객은 쇼핑라운지 화면 이용, 구매 건수는 주문완료 기준입니다.')


def _ga_hourly_chart(hours):
    if hours is None or hours.empty:
        st.info('시간대별 방문·구매 실적을 조회할 수 없습니다.');return
    ordered=hours.sort_values('hour').copy()
    x=ordered['hour'].astype(str).str.zfill(2)+'시'
    fig=go.Figure()
    fig.add_bar(x=x,y=ordered['activeUsers'],name='방문 고객 수',offsetgroup='vis',
        marker_color='#A8C2E8',hovertemplate='%{x}<br>방문 고객 %{y:,.0f}명<extra></extra>')
    fig.add_bar(x=x,y=ordered['transactions'],name='구매 건수',offsetgroup='sale',yaxis='y2',
        marker_color='#35598D',hovertemplate='%{x}<br>구매 건수 %{y:,.0f}건<extra></extra>')
    fig.update_layout(height=293,margin=dict(l=4,r=12,t=18,b=10),barmode='group',
        paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
        legend=dict(orientation='h',x=1,y=1.17,xanchor='right',font=dict(size=10,color='#50617B')),
        xaxis=dict(showgrid=False,nticks=12,tickfont=dict(size=10,color='#7B838E')),
        yaxis=dict(showgrid=True,gridcolor='#EFF1F3',zeroline=False,
            tickfont=dict(size=10,color='#848B94'),tickformat=',.0f'),
        yaxis2=dict(overlaying='y',side='right',showgrid=False,zeroline=False,
            tickfont=dict(size=10,color='#294A7B'),tickformat=',.0f'),
        bargap=.14,font=dict(family='Arial, sans-serif',color='#394354'))
    st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False})
    st.caption('한 고객이 여러 시간대에 방문할 수 있습니다. 구매 건수는 오른쪽 눈금을 참고해 주세요.')


def _ga_profile_rows(data,kind):
    """Select one proven demographic source. Never add GA4 and member estimates."""
    if data is None or data.empty:return None,None
    cols={'정보 출처','분류','방문 고객 수'}
    if not cols.issubset(data.columns):return None,None
    def group_rows(d):
        out=[]
        for _,row in d.iterrows():
            value=str(row['분류']).strip().lower()
            if kind=='os':
                key={'android':'Android','ios':'iOS'}.get(value)
            else:
                key={'남성':'남성','남':'남성','male':'남성','m':'남성',
                     '여성':'여성','여':'여성','female':'여성','f':'여성'}.get(value)
            n=pd.to_numeric(row['방문 고객 수'],errors='coerce')
            if key and pd.notna(n) and float(n)>=10:out.append((key,float(n)))
        if not out:return None
        grouped={}
        for k,v in out:grouped[k]=grouped.get(k,0)+v
        return grouped
    if kind=='os':return group_rows(data),'쇼핑라운지 화면 이용 · OS별'
    sources=list(data['정보 출처'].dropna().unique())
    sources.sort(key=lambda x:(0 if '회원' in str(x) else 1,str(x)))
    for source in sources:
        group=group_rows(data[data['정보 출처']==source])
        if group:return group,str(source)
    return None,None


def _ga_donut(kind,rows,source):
    st.markdown('<div class="ga-panel-heading">'+('기기별 비중' if kind=='os' else '성별 비중')+'</div>',
                unsafe_allow_html=True)
    if not rows:
        st.info('선택 기간에 확인할 수 있는 고객 정보가 없습니다.');return
    names=(['Android','iOS'] if kind=='os' else ['여성','남성'])
    names=[name for name in names if name in rows]
    values=[rows[name] for name in names]
    denom=sum(values)
    if denom<=0:st.info('표시할 수 있는 고객 수가 없습니다.');return
    colors=['#294A7B','#A8C2E8']
    chart,legend=st.columns([1.03,1.05],gap='small',vertical_alignment='top')
    with chart:
        fig=go.Figure(go.Pie(labels=names,values=values,hole=.65,sort=False,textinfo='none',
            marker=dict(colors=colors[:len(names)],line=dict(color='#FFF',width=2)),
            hovertemplate='%{label}<br>%{value:,.0f}명 (%{percent})<extra></extra>'))
        fig.update_layout(height=192,margin=dict(l=0,r=0,t=0,b=0),showlegend=False,
            paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
            annotations=[dict(text=('쇼핑라운지<br>기기별 고객 비중' if kind=='os' else '쇼핑라운지<br>성별 고객 비중'),x=.5,y=.5,showarrow=False,
                              font=dict(color='#465772',size=10))])
        st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False})
    with legend:
        items=[]
        for i,name in enumerate(names):
            ratio=values[i]/denom*100
            items.append(f'<div class="ga-donut-label"><span><i class="ga-dot" style="background:{colors[i]}"></i>'
                         f'{html.escape(name)}</span><strong>{ratio:.0f}%</strong></div>'
                         f'<div class="ga-panel-section" style="margin-top:-5px">{values[i]:,.0f}명</div>')
        st.markdown('<div style="min-height:192px;display:flex;flex-direction:column;justify-content:center">'+''.join(items)+'</div>',unsafe_allow_html=True)
    st.caption(('Android·iOS 이용 고객 수 기준 · 두 기기 이용 고객 중복 가능' if kind=='os' else
                '성별을 확인할 수 없는 고객은 제외 · '+(source or '정보 출처 확인 필요')))


def _ga_top_detail_products(screens,items):
    """Rank lounge item-detail page views, not all-property item revenue."""
    if screens is None or screens.empty or '페이지 유형' not in screens:return []
    detail=screens[screens['페이지 유형']=='상품 상세'].copy()
    if detail.empty:return []
    detail['id']=detail['unifiedScreenName'].astype(str).str.extract(r'>상품상세>(\d{6,})',expand=False)
    detail['id']=detail['id'].fillna(detail['unifiedScreenName'].astype(str))
    counts=detail.groupby('id',as_index=False)['screenPageViews'].sum().sort_values('screenPageViews',ascending=False).head(5)
    names={}
    if items is not None and not items.empty and {'itemId','itemName'}.issubset(items.columns):
        for _,row in items.iterrows():
            key=str(row['itemId']).strip()
            name=str(row['itemName']).strip()
            if key not in names and key and name and not empty_label(name):names[key]=name
    result=[]
    for _,row in counts.iterrows():
        code=str(row['id'])
        name=names.get(code, '상품 ID '+code if code.isdigit() else code.split('>')[-1])
        result.append((name,float(row['screenPageViews'])))
    return result


def _ga_top_product_panel(rank):
    st.markdown('<div class="ga-panel-heading">인기 상품 TOP 5</div>',unsafe_allow_html=True)
    st.markdown('<div class="ga-panel-section">쇼핑라운지 상품 상세 화면 조회 기준</div>',
                unsafe_allow_html=True)
    if not rank:
        st.info('해당 기간에 식별된 상품 상세 조회가 없습니다.');return
    largest=max(v for _,v in rank) or 1
    rows=[]
    for i,(name,value) in enumerate(rank,1):
        width=min(100,value/largest*100)
        rows.append('<div class="ga-rank-row">'
            f'<span class="ga-rank-number">{i}</span>'
            f'<span class="ga-rank-title" title="{html.escape(name,quote=True)}">{html.escape(name)}</span>'
            f'<div class="ga-rank-bar"><div class="ga-rank-fill" style="width:{width:.1f}%"></div></div>'
            f'<span class="ga-rank-value">{value:,.0f}</span></div>')
    st.markdown(''.join(rows),unsafe_allow_html=True)
    st.caption('상품 상세 화면을 본 횟수 기준입니다. 구매금액 순위와는 다릅니다.')


def _home_rank(title, rows, note, unit='', share_total=None, strip_prefix=''):
    if title:heading(title)
    if not rows:
        st.caption('조회 가능한 데이터가 없습니다.')
    else:
        largest=max(v for _,v in rows) or 1
        markup=[]
        for i,(name,value) in enumerate(rows,1):
            original=str(name)
            name=html.escape(original,quote=True)
            visible=html.escape(original.removeprefix(strip_prefix) if strip_prefix else original,quote=True)
            share=f'<small style="display:block;color:#62748C;font-weight:600">{value/share_total*100:.1f}%</small>' if share_total and share_total>0 else ''
            # Preserve the existing row layout; put the percentage beside the count.
            markup.append(f'<div class="ga-rank-row"><span class="ga-rank-number">{i}</span><span class="ga-rank-title" title="{name}">{visible}</span><div class="ga-rank-bar"><div class="ga-rank-fill" style="width:{value/largest*100:.2f}%"></div></div><span class="ga-rank-value">{value:,.0f}{unit}{share}</span></div>')
        st.markdown(''.join(markup),unsafe_allow_html=True)
    st.caption(note)



def _overview_rank_panel(title,rows,note,unit='',strip_prefix=''):
    st.markdown(f'<div class="ga-overview-rank-heading">{html.escape(title)}</div>',unsafe_allow_html=True)
    if not rows:
        st.caption('조회 가능한 데이터가 없습니다.')
        st.caption(note)
        return
    largest=max(v for _,v in rows) or 1
    markup=[]
    for i,(name,value) in enumerate(rows,1):
        original=str(name)
        full=html.escape(original,quote=True)
        visible=html.escape(original.removeprefix(strip_prefix) if strip_prefix else original)
        amount=f'{value:,.0f}{unit}'
        markup.append(f'<div class="ga-overview-rank-item">'
            f'<span class="ga-rank-number">{i}</span><span class="ga-overview-rank-name" title="{full}">{visible}</span>'
            f'<div class="ga-overview-rank-measure"><div class="ga-overview-rank-track">'
            f'<div class="ga-overview-rank-fill" style="width:{value/largest*100:.2f}%"></div></div>'
            f'<span class="ga-overview-rank-value">{amount}</span></div></div>')
    st.markdown('<div class="ga-overview-rank-list">'+''.join(markup)+'</div>',unsafe_allow_html=True)
    st.caption(note)


def _home_rows(df, label, metric, n=5):
    if df is None or df.empty or not {label,metric}.issubset(df.columns):return []
    d=df[[label,metric]].dropna().copy()
    d[metric]=pd.to_numeric(d[metric],errors='coerce')
    d=d[d[metric]>0]
    return [(str(k),float(v)) for k,v in d.groupby(label)[metric].sum().sort_values(ascending=False).head(n).items()]


def _home_click_text(value):
    """Normalize only a comparison copy; keep the reported dimension unchanged."""
    value=str(value).strip()
    return '' if value.lower() in ('','(not set)','(other)','(unknown)','unknown','none','nan','(data not available)') else value


def _home_click_location(value):
    """Classify explicit source screen paths, never a destination label."""
    value=_home_click_text(value)
    if not value:return '미확인'
    value=re.sub(r'\s*([>＞/|·:_-])\s*',r'\1',value)
    lounge=r'(?:쇼핑\s*라운지|shopping\s*[-_]?\s*lounge)'
    kt=r'KT\s*멤버십'
    # Accept the lounge root or its descendants, not a mere mention elsewhere.
    if re.match(r'^(?:'+kt+r'[>＞/|·:_-])?'+lounge+r'(?:$|[>＞/|·:_\s-])',value,re.I):
        return '쇼핑라운지'
    if re.match(r'^'+kt+r'(?:$|[>＞/|·:_\s-])',value,re.I):
        # A lounge mention in a nonstandard path is ambiguous, not an external screen.
        return '미확인' if re.search(lounge,value,re.I) else 'KT멤버십 외부'
    return '미확인'


def _home_click_classify(row):
    page=_home_click_location(row['이벤트 페이지 원문'])
    screen=_home_click_location(row['GA 화면 이름 원문'])
    label=_home_click_text(row['이벤트 라벨 원문'])
    area=_home_click_text(row['이벤트 영역 원문'])
    # User-confirmed KT membership-only control; never infer entry from it.
    # Area and label can be recorded in separate parameters (하단 + 바코드).
    control=re.sub(r'\s+','',area+' '+label).lower()
    barcode=bool(re.search(r'(?:하단|바텀|bottom|footer).*?(?:바코드|barcode)|(?:바코드|barcode).*?(?:하단|바텀|bottom|footer)',control)) or label.lower() in ('바코드','barcode')
    target=bool(re.search(r'쇼핑\s*라운지|shopping\s*[-_]?\s*lounge',label,re.I))
    if not label:return '제외','이벤트 라벨 미확인'
    if barcode:return '제외','KT멤버십 전용 하단 바코드'
    if page=='미확인':return '제외','실제 클릭 발생 이벤트 페이지 미확인'
    if screen!='미확인' and screen!=page:
        return '제외','이벤트 페이지와 GA 화면 이름 불일치'
    if page=='쇼핑라운지':
        return '내부 클릭','이벤트 페이지에서 쇼핑라운지 확인'
    if target:
        return '진입 버튼 후보','KT멤버십 외부 이벤트 페이지 + 쇼핑라운지 명시 라벨'
    return '제외','쇼핑라운지 진입 대상 미확인'


_ENTRY_PAGES=('KT멤버십_APP_메인','KT멤버십_APP_LNB','KT멤버십_APP_제휴상세페이지')


def _entry_target(page,area,label):
    """Use source tuples verified by the supplied exploration, not just keyword guesses."""
    p=_home_click_text(page);a=_home_click_text(area);l=_home_click_text(label)
    if not l or not a:return False
    # Barcode and coupon-download are not evidence of a shopping lounge entry click.
    if re.search(r'바코드|barcode|쿠폰\s*다운로드',l,re.I):return False
    if p not in _ENTRY_PAGES:return False
    if (p,a,l)==('KT멤버십_APP_메인','하단','쇼핑'):return True
    if (p,a,l)==('KT멤버십_APP_메인','제휴사프로모션배너','KT알파쇼핑'):return True
    return bool(re.search(r'쇼핑\s*라운지|shopping\s*[-_]?\s*lounge',l,re.I))


def _home_entry_report(cfg,token,start,end,meta,fields):
    page=fields.get('evt_page');area=fields.get('evt_area');label=fields.get('evt_label')
    if (not all(isinstance(x,str) and x.startswith('customEvent:') for x in (page,area,label))
        or len({page,area,label})!=3 or not field_is_available(meta,page,area,label,'eventCount')):
        return None,None,'진입 버튼을 구분할 수 있는 화면·영역·버튼 정보가 필요합니다.'
    origins={'orGroup':{'expressions':[f_eq(page,v) for v in _ENTRY_PAGES]}}
    targets={'orGroup':{'expressions':[
        f_regex(label,r'.*(쇼핑\s*라운지|shopping\s*[-_]?\s*lounge).*'),
        f_and(f_eq(page,_ENTRY_PAGES[0]),f_eq(area,'하단'),f_eq(label,'쇼핑')),
        f_and(f_eq(page,_ENTRY_PAGES[0]),f_eq(area,'제휴사프로모션배너'),f_eq(label,'KT알파쇼핑'))
    ]}}
    filt=f_and(f_eq('eventName','click_event'),origins,targets)
    metrics=['eventCount']+(['activeUsers'] if field_is_available(meta,'activeUsers') else [])
    data,raw=safe_query(cfg,token,start,end,[page,area,label],metrics,filt,limit=10000,sort='eventCount',show_error=False)
    if data is None and len(metrics)>1:
        data,raw=safe_query(cfg,token,start,end,[page,area,label],['eventCount'],filt,limit=10000,sort='eventCount',show_error=False)
    if data is None:return None,None,'KT멤버십 앱 진입 후보 조회 불가'
    d=data.rename(columns={page:'이벤트 페이지 원문',area:'이벤트 영역 원문',label:'이벤트 라벨 원문',
                           'eventCount':'클릭 수','activeUsers':'활성 사용자'})
    valid=[_entry_target(r['이벤트 페이지 원문'],r['이벤트 영역 원문'],r['이벤트 라벨 원문']) for _,r in d.iterrows()]
    mask=pd.Series(valid,index=d.index,dtype=bool)
    excluded=d[~mask].copy()
    d=d[mask].copy()
    # Keep each placement separate even when the event label is identical.
    d['진입 버튼']=d.apply(lambda r:' · '.join(str(r[k]) for k in ('이벤트 페이지 원문','이벤트 영역 원문','이벤트 라벨 원문')),axis=1) if not d.empty else pd.Series(dtype=str)
    # Keep the full tuple in raw data; omit only the repeated KT prefix on the chart.
    d['순위 표시']=d.apply(lambda r: str(r['이벤트 영역 원문'])+' · '+str(r['이벤트 라벨 원문'])+' ['+str(r['이벤트 페이지 원문']).removeprefix('KT멤버십_APP_')+']',axis=1) if not d.empty else pd.Series(dtype=str)
    d=d.sort_values('클릭 수',ascending=False)
    raw=raw or {};metadata=raw.get('metadata',{})
    incomplete=int(raw.get('rowCount',len(data)) or 0)>len(data)
    d.attrs['rank_incomplete']=incomplete
    note='KT멤버십 앱 내 쇼핑라운지 진입 버튼 클릭 수 기준'
    if incomplete:note+=' · 조회 가능한 데이터가 일부여서 순위를 표시하지 않습니다.'
    if metadata.get('subjectToThresholding') or metadata.get('dataLossFromOtherRow'):note+=' · GA4 개인정보 보호 또는 일부 항목 합산이 적용되었습니다.'
    return d,excluded,note


def _home_screen_popularity(screens,raw=None):
    """Rank all internal destination screen views, not first-next transitions.
    The exact UI path is preserved. Home and non-lounge screens are excluded.
    """
    if screens is None:return None,None,None,'쇼핑라운지 화면 보고서 조회 불가'
    data=screens.copy()
    roots=r'^KT멤버십>쇼핑라운지>(.+)$'
    child=data['unifiedScreenName'].astype(str).str.extract(roots,expand=False)
    keep=child.notna() & ~data['unifiedScreenName'].map(_first_click_home)
    data=data.loc[keep].copy()
    data['상위 화면']=child[keep].str.split('>').str[0]
    data=data.rename(columns={'unifiedScreenName':'페이지 제목 및 화면 이름 원문','screenPageViews':'조회수','activeUsers':'활성 사용자'})
    data=data.sort_values('조회수',ascending=False)
    total=float(data['조회수'].sum())
    data['조회 비중(%)']=data['조회수']/total*100 if total>0 else 0.0
    by_group=data.groupby('상위 화면',as_index=False)['조회수'].sum().sort_values('조회수',ascending=False)
    by_group['조회 비중(%)']=by_group['조회수']/total*100 if total>0 else 0.0
    raw=raw or {};meta=raw.get('metadata',{})
    incomplete=int(raw.get('rowCount',len(screens)) or 0)>len(screens)
    note='쇼핑라운지 홈을 제외한 내부 화면 조회수 기준입니다. 진입 직후의 이동 순위는 아닙니다.'
    if incomplete:note+=' · 상세표는 일부 데이터만 조회되었습니다. 상단 TOP 5는 별도로 조회합니다.'
    if meta.get('subjectToThresholding') or meta.get('dataLossFromOtherRow'):note+=' · GA4 개인정보 보호 또는 일부 항목 합산이 적용되었습니다.'
    data.attrs['rank_incomplete']=incomplete
    if incomplete:
        data['조회 비중(%)']=float('nan')
        by_group['조회 비중(%)']=float('nan')
    return data,by_group,(total if total>0 and not incomplete else None),note



def _home_destination_rank(cfg,token,start,end,meta,detail=None,detail_total=None):
    """Independent server-side top 5 of eligible screen names.
    Unlike a grouped rollup, one GA row per screen already contains that
    screen's full-period view count. rowCount > 5 is expected, not a failure.
    """
    note='쇼핑라운지 홈을 제외한 내부 화면 조회수 기준입니다.'
    rank=[];total=None;top_df=None
    if field_is_available(meta,'unifiedScreenName','screenPageViews'):
        scope=f_and(
            f_regex('unifiedScreenName',r'KT멤버십>쇼핑라운지>.+'),
            f_not(f_regex('unifiedScreenName',r'KT멤버십>쇼핑라운지>\s*(홈|메인|메인화면|HOME|MAIN)\s*'))
        )
        # GA orders all matching screen rows BEFORE returning only 5.
        # The independent total has the same filter but no screen breakdown.
        top_df,rank_raw=safe_query(cfg,token,start,end,['unifiedScreenName'],['screenPageViews'],
                                   scope,limit=5,sort='screenPageViews',show_error=False)
        if top_df is not None:
            top_df=top_df.rename(columns={'unifiedScreenName':'페이지 제목 및 화면 이름 원문','screenPageViews':'조회수'})
            rank=_home_rows(top_df,'페이지 제목 및 화면 이름 원문','조회수')
            if rank:
                t,total_raw=safe_query(cfg,token,start,end,[],['screenPageViews'],scope,limit=1,show_error=False)
                total=one(t,'screenPageViews')
                # A failed/inconsistent denominator must not suppress a valid rank.
                if total is None or total<=0 or total<sum(v for _,v in rank):
                    total=None
                else:
                    total=float(total)
                quality_flags=[(rank_raw or {}).get('metadata',{}),(total_raw or {}).get('metadata',{})]
                if any(m.get('dataLossFromOtherRow') or m.get('subjectToThresholding') or m.get('samplingMetadatas') for m in quality_flags):
                    note+=' · GA4에서 일부 항목을 제한하거나 합산했을 수 있습니다.'
                if total is None:note+=' · 전체 조회수를 확인할 수 없어 비중은 표시하지 않습니다.'
                else:
                    note+=' · 전체 내부 화면 조회수 대비 비중'
                    top_df['조회 비중(%)']=top_df['조회수']/total*100
                return rank,total,top_df,note
            # A successful empty report is not a network failure.
            if top_df.empty:
                return [],None,top_df,note+' · 선택 기간에 해당 화면 조회 없음'
    # If the smaller dedicated request fails, the already fetched detail was
    # server-sorted by screenPageViews. At least five qualifying rows within
    # that sorted prefix are sufficient for a top 5 even when the full table
    # is limited. A partial detail cannot establish the percentage denominator.
    if detail is not None and not detail.empty:
        fallback=_home_rows(detail,'페이지 제목 및 화면 이름 원문','조회수')
        if len(fallback)>=5 or not detail.attrs.get('rank_incomplete'):
            total=detail_total if detail_total and detail_total>=sum(v for _,v in fallback) else None
            top_df=pd.DataFrame(fallback,columns=['페이지 제목 및 화면 이름 원문','조회수'])
            return fallback,total,top_df,note+' · 기존 화면 조회 결과 기준'+(' · 전체 조회수를 확인할 수 없어 비중은 표시하지 않습니다.' if total is None else '')
    return [],None,None,note+' · GA4 순위 조회 불가'


def _home_click_reports(cfg,token,start,end,meta,fields):
    """Home only: separate click origins using event-scoped page and raw label.
    A screen title alone cannot prove where a click occurred. Unknown/conflicting
    sources remain in the diagnostics table and never enter either ranking.
    """
    page=fields.get('evt_page');label=fields.get('evt_label');area=fields.get('evt_area')
    if (not page or not label or not page.startswith('customEvent:') or
        not label.startswith('customEvent:') or page==label or
        not field_is_available(meta,page,label,'unifiedScreenName','eventCount')):
        return None,None,None,'클릭이 발생한 화면과 버튼 정보를 확인할 수 없습니다.'
    if not area or area in (page,label) or not area.startswith('customEvent:') or not field_is_available(meta,area):
        area=None
    dimensions=['unifiedScreenName',page,label]+([area] if area else [])
    target_regex=r'.*(쇼핑\s*라운지|shopping\s*[-_]?\s*lounge).*'
    # Query both possible origins, including suspicious screen/page mismatches,
    # then classify the actual event-page values locally. No session-channel filter.
    candidates={'orGroup':{'expressions':[
        f_regex(page,target_regex),
        f_regex('unifiedScreenName',target_regex)
    ]}}
    filt=f_and(f_eq('eventName','click_event'),candidates)
    metrics=['eventCount']+(['activeUsers'] if field_is_available(meta,'activeUsers') else [])
    d,raw=safe_query(cfg,token,start,end,dimensions,metrics,filt,limit=20000,sort='eventCount',show_error=False)
    if d is None and len(metrics)>1:
        d,raw=safe_query(cfg,token,start,end,dimensions,['eventCount'],filt,limit=20000,sort='eventCount',show_error=False)
    if d is None:return None,None,None,'GA4 클릭 측정기준 조합 조회 불가'
    d=d.rename(columns={'unifiedScreenName':'GA 화면 이름 원문',page:'이벤트 페이지 원문',
                        label:'이벤트 라벨 원문','eventCount':'클릭 수','activeUsers':'클릭 고객 수',
                        **({area:'이벤트 영역 원문'} if area else {})})
    if not area:d['이벤트 영역 원문']=''
    # Preserve original label, page and area text (including its punctuation).
    if not d.empty:
        classification=d.apply(_home_click_classify,axis=1)
        d['클릭 구분']=[v[0] for v in classification]
        d['판정 근거']=[v[1] for v in classification]
    else:
        d['클릭 구분']=pd.Series(dtype='object')
        d['판정 근거']=pd.Series(dtype='object')
    d=d[['클릭 구분','판정 근거','이벤트 라벨 원문','이벤트 페이지 원문','GA 화면 이름 원문',
         '이벤트 영역 원문','클릭 수']+(['클릭 고객 수'] if '클릭 고객 수' in d else [])]
    entry=d[d['클릭 구분']=='진입 버튼 후보'].copy()
    internal=d[d['클릭 구분']=='내부 클릭'].copy()
    excluded=d[d['클릭 구분']=='제외'].copy()
    metadata=(raw or {}).get('metadata',{})
    count=int((raw or {}).get('rowCount',len(d)) or 0)
    notes=[]
    if count>len(d):notes.append(f'조회된 데이터 {len(d):,}/{count:,}개 · 순위는 표시하지 않습니다.')
    if metadata.get('dataLossFromOtherRow'):notes.append('일부 클릭 항목이 기타로 합쳐져 확인 가능한 버튼만 집계합니다.')
    if metadata.get('subjectToThresholding'):notes.append('GA4 개인정보 보호 기준이 적용되었습니다.')
    if not area:notes.append('클릭 영역 정보를 확인할 수 없습니다.')
    note=' · '.join(notes)
    # Limit is not a top-N by label: when truncated, do not show a false rank.
    for result in (entry,internal,excluded):
        result.attrs['rank_incomplete']=count>len(d)
    return entry,internal,excluded,note



# First click is a visit-level observation, not the most frequently clicked button.
# The Data API cannot reconstruct per-visit sequences from eventCount aggregates.
# A dedicated event or event-scoped flag may be used ONLY after its collection
# contract (one emission for the first home click per lounge visit, reset on
# new visit, not on rerender/navigation) is confirmed by the property owner.
def _first_click_candidates(cfg,token,start,end,meta):
    pattern=r'.*(first.*click|click.*first|첫.*클릭|최초.*클릭|click.*(?:order|index|seq)|(?:order|index|seq).*click).*'
    rows=[]
    for item in custom_dimensions(meta):
        field=str(item.get('apiName',''))
        ui=str(item.get('uiName',''))
        if field.startswith('customEvent:') and re.fullmatch(pattern,field+' '+ui,re.I):
            rows.append({'구분':'이벤트 범위 측정기준 후보','원문':field,'표시 이름':ui,
                         '이벤트 수':None,'상태':'방문별 1회 수집 정의 확인 필요'})
    if field_is_available(meta,'eventName','eventCount'):
        data,raw=safe_query(cfg,token,start,end,['eventName'],['eventCount'],
                            f_regex('eventName',pattern),limit=200,sort='eventCount',show_error=False)
        if data is not None:
            for _,row in data.iterrows():
                rows.append({'구분':'이벤트 이름 후보','원문':row['eventName'],'표시 이름':'',
                             '이벤트 수':row['eventCount'],'상태':'방문별 1회 수집 정의 확인 필요'})
        else:
            rows.append({'구분':'이벤트 이름 조회 상태','원문':'','표시 이름':'','이벤트 수':None,
                         '상태':'GA4 조회 실패 · 후보 없음으로 해석하지 않음'})
    return pd.DataFrame(rows,columns=['구분','원문','표시 이름','이벤트 수','상태'])


def _first_click_home(value,extra=()):
    # Exact home roots only. A prefix match would also accept detail/order pages.
    value=_home_click_text(value)
    if not value:return False
    norm=lambda x:re.sub(r'\s+','',str(x)).replace('＞','>').casefold()
    homes={'KT멤버십>쇼핑라운지','쇼핑라운지'}
    for root in tuple(homes):
        homes.update(root+'>'+part for part in ('홈','메인','메인화면','HOME','MAIN'))
    return norm(value) in {norm(x) for x in (*homes,*extra) if _home_click_text(x)}


def _first_click_report(cfg,token,start,end,meta,fields):
    """Return exact first-click aggregate only for a verified collection contract.
    No estimation, distinct-user substitution, session count, or top-click fallback.
    """
    setting=cfg.get('first_click') or {}
    event=str(setting.get('event') or '').strip()
    flag=str(setting.get('flag_field') or '').strip()
    flag_value=str(setting.get('flag_value') or '').strip()
    page=fields.get('evt_page');label=fields.get('evt_label');area=fields.get('evt_area')
    if setting.get('verified_per_visit') is not True or not event and not flag:
        return None,None,_first_click_candidates(cfg,token,start,end,meta),(
            '첫 클릭 전용 이벤트/측정기준 확인 필요 · 전체 클릭 수로 대체하지 않음')
    if not event:event='click_event'
    if event=='click_event' and not flag:
        return None,None,None,'일반 click_event만으로는 방문별 첫 클릭을 식별할 수 없습니다.'
    if flag and (not flag.startswith('customEvent:') or not flag_value or not field_is_available(meta,flag)):
        return None,None,None,'첫 클릭 플래그 측정기준 또는 설정값 확인 필요'
    if (not page or not label or page==label or
        not page.startswith('customEvent:') or not label.startswith('customEvent:') or
        (flag and flag in (page,label,area)) or
        not field_is_available(meta,page,label,'unifiedScreenName','eventCount')):
        return None,None,None,'이벤트 페이지·라벨 측정기준 확인 필요'
    if not area or area in (page,label) or not area.startswith('customEvent:') or not field_is_available(meta,area):
        area=None
    dims=['unifiedScreenName',page,label]+([area] if area else [])
    filt=f_and(f_eq('eventName',event),f_eq(flag,flag_value) if flag else None)
    d,raw=safe_query(cfg,token,start,end,dims,['eventCount'],filt,limit=20000,sort='eventCount',show_error=False)
    if d is None:return None,None,None,'첫 클릭 이벤트 조회 불가 · GA4 측정기준 또는 필터 확인 필요'
    d=d.rename(columns={'unifiedScreenName':'GA 화면 이름 원문',page:'이벤트 페이지 원문',
                        label:'이벤트 라벨 원문','eventCount':'첫 클릭 수',
                        **({area:'이벤트 영역 원문'} if area else {})})
    if not area:d['이벤트 영역 원문']=''
    extra=setting.get('home_pages',[])
    extra=tuple(str(x) for x in extra) if isinstance(extra,(tuple,list)) else ()
    reasons=[]
    for _,row in d.iterrows():
        origin=row['이벤트 페이지 원문'];screen=row['GA 화면 이름 원문']
        # Explicit home-event-page AND home-screen evidence. An unidentified
        # or conflicting screen is not accepted, even with a first-click tag.
        if not _first_click_home(origin,extra) or not _first_click_home(screen):
            reason='홈 클릭 발생 화면 미확인 또는 불일치'
        elif not _home_click_text(row['이벤트 라벨 원문']):
            reason='이벤트 라벨 미확인'
        else:
            # User-confirmed membership-only control, even if mislabeled as home.
            control=re.sub(r'\s+','',str(row['이벤트 영역 원문'])+' '+str(row['이벤트 라벨 원문'])).lower()
            if (_home_click_text(row['이벤트 라벨 원문']).lower() in ('바코드','barcode') or
                re.search(r'(?:하단|바텀|bottom|footer).*?(?:바코드|barcode)|(?:바코드|barcode).*?(?:하단|바텀|bottom|footer)',control)):
                reason='KT멤버십 전용 하단 바코드'
            else:reason='집계 포함'
        reasons.append(reason)
    d['판정 근거']=reasons
    d['이벤트 이름 원문']=event
    if flag:
        d['첫 클릭 플래그 측정기준']=flag
        d['첫 클릭 플래그 값']=flag_value
    keep=d[d['판정 근거']=='집계 포함'].copy()
    rejected=d[d['판정 근거']!='집계 포함'].copy()
    count=int((raw or {}).get('rowCount',len(d)) or 0)
    metadata=(raw or {}).get('metadata',{})
    incomplete=count>len(d) or metadata.get('dataLossFromOtherRow') or metadata.get('subjectToThresholding')
    if incomplete:
        keep.attrs['rank_incomplete']=True
        return keep,rejected,None,'GA4 행 제한·병합 또는 개인정보 보호 임계값 적용 · 정확한 TOP 5 미표시'
    total=float(keep['첫 클릭 수'].sum())
    keep['비중(%)']=keep['첫 클릭 수']/total*100 if total>0 else 0.0
    return keep,rejected,None,('방문별 1회 수집 확인된 이벤트 · 홈 화면·라벨 원문 기준 · 미식별/충돌 제외'
        if total>0 else '선택 기간에 확인 가능한 첫 클릭 이벤트 없음')


def _home_age(age):
    if age is None or age.empty:
        st.caption('조회 가능한 연령 정보가 없습니다.');return
    for source in sorted(age['정보 출처'].dropna().unique(),key=lambda x:('회원' not in str(x),str(x))):
        d=age[age['정보 출처']==source].copy()
        d=d[~d['분류'].astype(str).map(lambda x:empty_label(x) or x.lower() in ('unknown','미확인','미설정'))]
        d=d.dropna(subset=['방문 비중(%)','방문 고객 수'])
        d=d[d['방문 비중(%)']>0].sort_values('분류',key=lambda x:x.astype(str))
        if d.empty:continue
        names=d['분류'].astype(str).tolist(); values=d['방문 비중(%)'].astype(float).tolist()
        colors=['#172E50','#294A7B','#466A9D','#658CBE','#8DAAD0','#B5CBE6','#D8E4F3']
        colors=[colors[i%len(colors)] for i in range(len(names))]
        remainder=100-sum(values)
        if remainder>0.01:
            names.append('기타·미확인');values.append(remainder);colors.append('#E5E9EF')
        chart,legend=st.columns([1.03,1.05],gap='small',vertical_alignment='top')
        with chart:
            fig=go.Figure(go.Pie(labels=names,values=values,hole=.65,sort=False,textinfo='none',marker=dict(colors=colors,line=dict(color='#FFF',width=2)),hovertemplate='%{label}<br>%{value:.1f}%<extra></extra>'))
            fig.update_layout(height=192,margin=dict(l=0,r=0,t=0,b=0),showlegend=False,paper_bgcolor='rgba(0,0,0,0)',annotations=[dict(text='쇼핑라운지<br>연령별 고객 비중',x=.5,y=.5,showarrow=False,font=dict(color='#465772',size=10))])
            st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False})
        with legend:
            st.markdown(''.join(f'<div class="ga-donut-label" style="margin:0;min-height:21px"><span><i class="ga-dot" style="background:{color}"></i>{html.escape(name+'대' if name.isdigit() else name)}</span><strong>{value:.1f}%</strong></div>' for name,value,color in zip(names,values,colors)),unsafe_allow_html=True)
        st.caption(str(source)+' · 미확인 및 비공개 고객은 기타에 포함');return
    st.caption('공개 가능한 연령 정보가 없습니다.')


def _overview_share_rows(rows):
    """Normalize the same public categories as the previous overview."""
    valid=[]
    for key,value in rows or []:
        n=pd.to_numeric(value,errors='coerce')
        if pd.notna(n) and 0<float(n)<float('inf'):
            valid.append((str(key),float(n)))
    total=sum(n for _,n in valid)
    return sorted([(k,100*n/total) for k,n in valid],key=lambda x:-x[1]) if total>0 else []


def _overview_share_label(rate):
    return f'{rate:.1f}%'


def _overview_donut(title,center,rows,note):
    """Direct labels in the donut; very small slices have outside labels."""
    st.markdown(f'<div class="ga-panel-heading">{html.escape(title)}</div>',unsafe_allow_html=True)
    rates=_overview_share_rows(rows)
    if not rates:
        st.caption('선택 기간에 표시할 고객 정보가 없습니다.');return
    names,values=map(list,zip(*rates))
    labels=[_overview_share_label(v) for v in values]
    colors=['#203D65','#5276A6']
    fig=go.Figure(go.Pie(labels=names,values=values,hole=.53,sort=False,
        rotation=0,direction='clockwise',
        text=[html.escape(k)+'<br>'+html.escape(p) for k,p in zip(names,labels)],
        textinfo='text',textposition=['inside' if v>=17 else 'outside' for v in values],
        insidetextorientation='horizontal',insidetextfont=dict(color='#FFFFFF',size=13),
        outsidetextfont=dict(color='#294A7B',size=11),
        marker=dict(colors=colors[:len(names)],line=dict(color='#FFFFFF',width=2)),
        hovertemplate='%{label}<br>%{customdata}<extra></extra>',customdata=labels))
    fig.update_layout(height=237,margin=dict(l=14,r=14,t=14,b=14),showlegend=False,
        paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family='Arial, sans-serif',color='#294A7B'))
    st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False},key='home20_donut_'+title)
    st.caption(note)


def _overview_profile_bars(title,rows,note):
    """Direct category labels and percentages; no detached legend."""
    st.markdown(f'<div class="ga-panel-heading">{html.escape(title)}</div>',unsafe_allow_html=True)
    rates=_overview_share_rows(rows)
    if not rates:
        st.caption(note or '선택 기간에 표시할 고객 정보가 없습니다.');return
    markup=[]
    for i,(name,rate) in enumerate(rates):
        label=html.escape(_overview_share_label(rate))
        name=html.escape(name,quote=True)
        primary=' ga-profile-bar-primary' if i==0 else ''
        markup.append(f'<div class="ga-profile-bar-row{primary}" title="{name} · {label}">'
            f'<span class="ga-profile-bar-name">{name}</span>'
            f'<div class="ga-profile-bar-track"><div class="ga-profile-bar-fill" style="width:{rate:.5f}%"></div></div>'
            f'<span class="ga-profile-bar-value">{label}</span></div>')
    st.markdown('<div class="ga-profile-bars">'+''.join(markup)+'</div>',unsafe_allow_html=True)
    st.caption(note)

def _overview_age_rows(age):
    if age is None or age.empty:return [],'연령 정보 확인 필요'
    for source in sorted(age['정보 출처'].dropna().unique(),key=lambda x:('회원' not in str(x),str(x))):
        d=age[age['정보 출처']==source].copy()
        d=d[~d['분류'].astype(str).map(lambda x:empty_label(x) or x.lower() in ('unknown','미확인','미설정'))]
        d=d.dropna(subset=['방문 비중(%)','방문 고객 수'])
        d=d[d['방문 비중(%)']>0].sort_values('분류',key=lambda x:x.astype(str))
        if d.empty:continue
        rows=[(str(k)+'대' if str(k).isdigit() else str(k),float(v)) for k,v in zip(d['분류'],d['방문 비중(%)'])]
        remainder=100-sum(v for _,v in rows)
        if remainder>0.01:rows.append(('기타·미확인',remainder))
        return rows,str(source)+' · 미확인 및 비공개 고객은 기타에 포함'
    return [],'연령 정보 확인 필요'


def _overview_product_rows(screens):
    # Names and counts both come from lounge detail screens; no property-wide item lookup.
    if screens is None or screens.empty:return []
    d=screens[screens['페이지 유형']=='상품 상세']
    products={}
    for _,r in d.iterrows():
        title=str(r['unifiedScreenName']).split('>상품상세>',1)[-1]
        m=re.match(r'(\d{6,})(?:[_ ]+(.*))?$',title)
        code=m.group(1) if m else title
        name=(m.group(2) or '상품 ID '+code) if m else title
        n=pd.to_numeric(r['screenPageViews'],errors='coerce')
        if pd.isna(n) or n<=0:continue
        old=products.get(code,(name,0.0))
        products[code]=(old[0] if not old[0].startswith('상품 ID ') else name,old[1]+float(n))
    return sorted(products.values(),key=lambda x:x[1],reverse=True)[:5]


def _overview_trend(frame,period,mode):
    field={'일별':'date','주별':'yearWeek','월별':'yearMonth'}[period]
    if frame is None or frame.empty or field not in frame:
        st.caption('선택 기간에 표시할 실적이 없습니다.');return None
    d=frame.sort_values(field).copy()
    raw=d[field].astype(str)
    if period=='일별':labels=pd.to_datetime(raw,format='%Y%m%d',errors='coerce').dt.strftime('%m.%d')
    elif period=='주별':labels=raw.str[:4]+'년 '+raw.str[4:]+'주'
    else:labels=raw.str[:4]+'.'+raw.str[4:]
    second,unit={'구매 건수':('transactions','건'),'구매금액':(GROSS_REVENUE,'원'),'구매 고객 수':('totalPurchasers','명')}[mode]
    if not {'activeUsers',second}.issubset(d.columns):
        st.caption('선택한 지표를 조회할 수 없습니다.');return None
    fig=go.Figure()
    fig.add_bar(x=labels,y=d['activeUsers'],customdata=raw,name='방문 고객 수',marker_color='#A8C2E8',hovertemplate='%{x}<br>방문 고객 %{y:,.0f}명<extra></extra>')
    fig.add_scatter(x=labels,y=d[second],customdata=raw,name=mode,yaxis='y2',mode='lines+markers',line=dict(color='#294A7B',width=2.7),marker=dict(size=5),hovertemplate='%{x}<br>'+mode+' %{y:,.0f}'+unit+'<extra></extra>')
    fig.update_layout(height=265,margin=dict(l=4,r=10,t=25,b=10),clickmode='event+select',
        legend=dict(orientation='h',x=1,y=1.13,xanchor='right',font=dict(size=10)),
        xaxis=dict(showgrid=False,nticks=8,tickfont=dict(size=10)),
        yaxis=dict(showgrid=True,gridcolor='#EFF1F3',tickformat=',.0f',title='방문 고객 (명)',rangemode='tozero'),
        yaxis2=dict(overlaying='y',side='right',showgrid=False,tickformat=',.0f',title=mode+' ('+unit+')',rangemode='tozero'),
        paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(color='#536782'))
    try:
        event=st.plotly_chart(fig,use_container_width=True,key='home17_trend_'+period+'_'+mode+'_'+str(raw.iloc[0] if len(raw) else '')+'_'+str(raw.iloc[-1] if len(raw) else ''),on_select='rerun',selection_mode='points',config={'displayModeBar':False})
        points=event.selection.points if hasattr(event,'selection') else []
        if points and period=='일별':
            v=points[0].get('customdata')
            return str(v[0] if isinstance(v,(tuple,list)) else v) if v else None
    except TypeError:
        st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False})
    return None


def _overview_step_funnel(frame):
    if frame is None or frame.empty:return False
    names=frame['단계'].astype(str).tolist()
    values=funnel_values(frame)
    actual=[n for n in values if n is not None and pd.notna(n)]
    if not actual:return False
    colors=['#172E50','#305687','#658CBE','#A2BBDE']
    labels=[human_number(n)+'명' if n is not None else '조회 불가' for n in values]
    rates=[funnel_pct(n,values[0]) for n in values]
    fig=go.Figure(go.Bar(x=list(range(len(names))),y=values,width=.7,marker_color=[colors[min(i,3)] for i in range(len(names))],text=labels,textposition='outside',cliponaxis=False,customdata=rates,hovertemplate='%{text}<br>방문 대비 %{customdata}<extra></extra>'))
    for i in range(len(values)-1):
        if values[i] is not None and values[i+1] is not None:
            fig.add_shape(type='path',path=f'M {i+.35},{values[i]} H {i+.5} V {values[i+1]} H {i+.65}',line=dict(color='#91A6C2',width=1.6,dash='dot'))
    top=max(actual+[1])
    fig.update_layout(height=210,margin=dict(l=8,r=8,t=25,b=8),showlegend=False,
        xaxis=dict(tickmode='array',tickvals=list(range(len(names))),ticktext=[html.escape(n)+'<br>'+r for n,r in zip(names,rates)],fixedrange=True),
        yaxis=dict(range=[0,top*1.22],tickformat=',.0f',gridcolor='#E9EFF7',fixedrange=True),
        paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(color='#294A7B'))
    st.plotly_chart(fig,use_container_width=True,key='home17_funnel',config={'displayModeBar':False})
    return True


def main_page(cfg,token,start,end,fields,meta):
    """Compact overview: actual GA values only; other menu reports untouched."""
    compare=st.session_state.get('ga4_compare_v6',True)
    previous=st.session_state.get('ga4_compare_dates_v6',previous_period(start,end)) if compare else None
    summaries=overview_summary_pair(cfg,token,start,end,previous)
    v,p=summaries[0]
    old_v,old_p=summaries[1] if compare and len(summaries)>1 else ({},{})
    base=daily_merge(cfg,token,start,end,meta,'일별')
    f=funnel(cfg,token,start,end,fields.get('page1'))
    conversion=stat_ratio(f[1],f[0]) if f else None
    if conversion is not None and not 0<=conversion<=1:conversion=None
    trend=base if base is not None and not base.empty else pd.DataFrame()
    specs=[
        ('방문 고객 수',v,old_v,'activeUsers','명','users','쇼핑라운지 화면 이용','visits'),
        ('구매 고객 수',p,old_p,'totalPurchasers','명','users','주문완료 구매 고객','buyers'),
        ('구매금액',p,old_p,GROSS_REVENUE,'원','coins','주문완료 기준','revenue'),
        ('구매 건수',p,old_p,'transactions','건','cart','주문완료 거래','orders')]
    cards=[]
    for label,cur,old,metric,unit,icon,note,uid in specs:
        n=cur.get(metric)
        value='조회 불가' if n is None or pd.isna(n) else human_number(n)+unit
        cards.append(_ga_metric_tile(label,value,icon,note,change_ratio(n,old.get(metric)) if compare else None,trend[metric] if metric in trend else None,uid))
    cards.append(_ga_metric_tile('구매 전환율',f'{conversion*100:.2f}%' if conversion is not None else '확인 필요','ratio','방문 후 구매까지 이어진 고객 비율',None,None,'conversion'))
    st.markdown('<div class="ga-home-kpis">'+''.join(cards)+'</div>',unsafe_allow_html=True)
    if conversion is None:st.caption('방문 후 구매까지 이어진 고객 수를 확인할 수 없어 전환율을 표시하지 않습니다.')

    left,right=st.columns([1.3,1],gap='medium')
    with left:
        with st.container(key='ga_home_trend'):
            heading('기간별 이용 및 구매 추이')
            a,b=st.columns([1,1],gap='small')
            with a:
                period=st.segmented_control('집계 단위',['일별','주별','월별'],default='일별',key='home17_period',label_visibility='collapsed') or '일별'
            with b:
                mode=st.selectbox('구매 지표',['구매 건수','구매금액','구매 고객 수'],key='home17_trend_metric',label_visibility='collapsed')
            data=base if period=='일별' else daily_merge(cfg,token,start,end,meta,period)
            selected=_overview_trend(data,period,mode)
            st.caption('일별 그래프에서 날짜를 선택하면 오른쪽 시간대별 실적을 확인할 수 있습니다. 구매 지표는 오른쪽 눈금 기준입니다.')
    with right:
        with st.container(key='ga_home_hours'):
            heading('시간대별 이용 현황')
            options=['전체 기간']+[str(start+dt.timedelta(days=i)) for i in range((end-start).days+1)]
            daykey='home17_hour_date'
            if st.session_state.get(daykey) not in options:st.session_state[daykey]='전체 기간'
            selection_id=(str(start),str(end),period,mode,selected)
            if selected and st.session_state.get('home17_last_selection')!=selection_id:
                parsed=pd.to_datetime(selected,format='%Y%m%d',errors='coerce')
                if pd.notna(parsed) and str(parsed.date()) in options:st.session_state[daykey]=str(parsed.date())
            st.session_state['home17_last_selection']=selection_id
            day=st.selectbox('시간대 분석 날짜',options,key=daykey,label_visibility='collapsed')
            hs,he=(start,end) if day=='전체 기간' else (dt.date.fromisoformat(day),dt.date.fromisoformat(day))
            hours=visitor_hours(cfg,token,hs,he,meta)
            _ga_hourly_chart(hours)

    with st.container(key='ga_home_journey'):
        heading('구매 전환 흐름')
        journey,reason,_=ordered_funnel_report(cfg,token,start,end,fields.get('page1'),meta)
        if not _overview_step_funnel(journey):st.caption('구매 단계별 고객 수를 확인할 수 없습니다.')
        st.caption('선택 기간 각 단계를 순서대로 이용한 고객 기준이며, 여러 방문에 걸쳐 구매했을 수 있습니다.')

    screen,raw=page_data(cfg,token,start,end)
    channel=optional_report(cfg,token,start,end,meta,['sessionDefaultChannelGroup'],['sessions'],VISIT_FILTER,limit=500,sort='sessions')
    entry,_,entry_note=_home_entry_report(cfg,token,start,end,meta,fields)
    entry_rank=[] if entry is None or entry.attrs.get('rank_incomplete') else _home_rows(entry,'순위 표시','클릭 수')
    entry_total=float(entry['클릭 수'].sum()) if entry_rank else None
    destination,screen_groups,destination_detail_total,destination_note=_home_screen_popularity(screen,raw)
    destination_rank,destination_total,destination_top,destination_rank_note=_home_destination_rank(cfg,token,start,end,meta,destination,destination_detail_total)
    st.divider()
    a,b,c=st.columns(3,gap='medium')
    with a:_home_rank('유입 채널 TOP 5',_home_rows(channel,'sessionDefaultChannelGroup','sessions'),'방문 횟수(세션 수) 기준','회')
    with b:_home_rank('KT멤버십 앱 진입 버튼 TOP 5',entry_rank,entry_note,'회',share_total=entry_total)
    with c:_home_rank('쇼핑라운지 내부 방문 화면 TOP 5',destination_rank,destination_rank_note,'회',share_total=destination_total,strip_prefix='KT멤버십>쇼핑라운지>')

    gender,age,operating=profile_summary(cfg,token,start,end,meta,fields)
    os_rows,os_source=_ga_profile_rows(operating,'os')
    gender_rows,gender_source=_ga_profile_rows(gender,'gender')
    age_rows,age_note=_overview_age_rows(age)
    grades,_,grade_note=grade_uv_report(cfg,token,start,end,meta,fields)
    grade_rows=[]
    if grades is not None and not grades.empty:
        grade_rows=[(str(k),float(n)) for k,n in zip(grades['멤버십 등급'],grades['활성 사용자']) if pd.notna(n) and float(n)>=10 and str(k).strip().casefold() not in MISSING and not empty_label(str(k).strip())]
    st.divider()
    heading('방문 고객 특성','쇼핑라운지 이용 활성 사용자 기준 · 구매 고객만을 집계한 것이 아닙니다.')
    a,b,c,d=st.columns(4,gap='medium')
    with a:_overview_donut('기기별 비중','기기별 고객 비중',list((os_rows or {}).items()),'Android·iOS 고객 기준 · 중복 가능')
    with b:_overview_donut('성별 비중','성별 고객 비중',list((gender_rows or {}).items()),str(gender_source or '성별 정보 확인 필요')+' · 미확인 제외')
    with c:_overview_profile_bars('연령별 비중',age_rows,age_note)
    with d:
        if grade_rows:
            _overview_profile_bars('등급별 비중',grade_rows,grade_note+' · 공개 등급 합계 대비 비중')
        else:
            _overview_profile_bars('등급별 비중',[],grade_note if grades is None else '공개 가능한 등급별 고객이 없습니다. 10명 미만 및 미확인 등급은 제외합니다.')

    popular=screen[screen['페이지 유형']=='상품 상세'].copy() if screen is not None and not screen.empty else None
    promo=screen[screen['페이지 유형']=='기획전'].copy() if screen is not None and not screen.empty else None
    top_rank=_overview_product_rows(screen)
    page_limited=bool(raw and int(raw.get('rowCount',0) or 0)>len(screen)) if screen is not None else False
    limited_note=' · 일부 화면만 조회됨' if page_limited else ''
    # Independently sorted requests: a quantity TOP 5 is not a revenue TOP 5.
    purchase_qty_note='주문완료 상품 구매 수량 기준'
    purchase_qty=optional_report(cfg,token,start,end,meta,['itemId','itemName'],['itemsPurchased'],order_filter(),limit=1000,sort='itemsPurchased')
    if field_is_available(meta,'grossItemRevenue'):
        revenue_metric='grossItemRevenue'
        purchase_revenue_note='주문완료 상품 총 구매 수익 기준'
    else:
        revenue_metric='itemRevenue'
        purchase_revenue_note='주문완료 상품 수익 기준(환불 반영)'
    purchase_revenue=optional_report(cfg,token,start,end,meta,['itemId','itemName'],[revenue_metric],order_filter(),limit=1000,sort=revenue_metric)

    st.divider()
    heading('인기 상품 TOP 5')
    a,b,c=st.columns(3,gap='medium')
    with a:
        _overview_rank_panel('상세페이지 조회수',top_rank,'상품 상세페이지 조회수 기준'+limited_note,'회')
    with b:
        _overview_rank_panel('구매수량',_home_rows(purchase_qty,'itemName','itemsPurchased'),purchase_qty_note,'개')
    with c:
        _overview_rank_panel('구매금액',_home_rows(purchase_revenue,'itemName',revenue_metric),purchase_revenue_note,'원')

    st.divider()
    heading('인기 기획전 TOP 5')
    a,b=st.columns(2,gap='medium')
    with a:
        _overview_rank_panel('조회수',_home_rows(promo,'unifiedScreenName','screenPageViews'),
            '기획전 화면별 조회수 기준'+limited_note,'회',strip_prefix='KT멤버십>쇼핑라운지>기획전>')
    with b:
        _overview_rank_panel('방문 고객 수',_home_rows(promo,'unifiedScreenName','activeUsers'),
            '기획전 화면별 활성 사용자 기준'+limited_note,'명',strip_prefix='KT멤버십>쇼핑라운지>기획전>')

    # Retain all business detail tables, not technical click diagnostics.
    labels={'date':'날짜','activeUsers':'방문 고객 수','sessions':'방문 횟수','screenPageViews':'조회수','totalPurchasers':'구매 고객 수','transactions':'구매 건수',GROSS_REVENUE:'구매금액(원)','unifiedScreenName':'페이지 제목 및 화면 이름 원문','sessionDefaultChannelGroup':'유입 채널','hour':'시간대','itemId':'상품코드','itemName':'상품명','itemsPurchased':'구매수량','grossItemRevenue':'상품 총 구매 수익(원)','itemRevenue':'상품 수익(원)'}
    def korean(df):return df.rename(columns=labels) if df is not None else None
    with st.expander('전체 상세 데이터',expanded=False):
        full_data_tabs([
            ('기간별 실적',korean(base),'선택 기간 일별 이용 및 주문완료 실적. 날짜별 고객 수는 중복될 수 있습니다.'),
            ('구매 전환 흐름',journey,'선택 기간 각 단계를 순서대로 이용한 고객 기준. 여러 방문에 걸쳐 완료했을 수 있습니다.'),
            ('유입 채널',korean(channel),'방문 횟수 기준'),
            ('앱 진입 버튼',entry,'KT멤버십 앱 내 버튼별 클릭 수와 이용 고객 수',entry_note),
            ('구매 상품',korean(purchase_qty),purchase_qty_note),
            ('상품 구매금액',korean(purchase_revenue),purchase_revenue_note),
            ('성별',gender,'회원 정보와 GA4 추정 고객 정보를 구분합니다.'),
            ('연령',age,'회원 정보와 GA4 추정 고객 정보를 구분합니다.'),
            ('Android/iOS',operating,'기기별 쇼핑라운지 실적'),
            ('멤버십 등급',grades,grade_note),
            ('24시간 유입·구매',korean(hours),'시간대 분석 날짜: '+day+' · 여러 시간대의 고객 수는 중복될 수 있습니다.'),
            ('상품 상세 TOP',korean(popular),'쇼핑라운지 상품 상세 화면 조회'),
            ('기획전',korean(promo),'기획전 화면별 방문 및 조회'),
            ('내부 방문 화면 TOP 5',destination_top,'홈을 제외한 전체 조회 순위',destination_rank_note),
            ('내부 방문 화면',destination,'홈을 제외한 내부 화면별 조회수 및 화면명 원문',destination_note),
            ('화면 유형별 조회',screen_groups,'내부 화면 유형별 조회수',destination_note)
        ],start,end,'overview',show_header=False)

def customers_page(cfg,token,start,end,fields,meta):
    st.subheader('쇼핑라운지 고객 분석')
    st.caption('성별, 연령, 기기, 등급별로 방문 및 구매 고객을 확인할 수 있습니다. 회원 정보와 GA4 추정 정보는 구분합니다.')
    kind=st.segmented_control('분석 항목',
        ['성별·연령','Android/iOS','멤버십 등급','로그인 유형','신규·재방문','재구매'],
        default='성별·연령',key='v10_customer_kind') or '성별·연령'
    results=[]
    if kind=='성별·연령':
        gender=profile_table(cfg,token,start,end,meta,fields,'성별')
        age=profile_table(cfg,token,start,end,meta,fields,'연령')
        a,b=st.columns(2)
        with a:print_compact_table('성별 · 방문/구매 고객',gender,25)
        with b:print_compact_table('연령대 · 방문/구매 고객',age,25)
        results=[('성별',gender,'KT멤버십 회원 정보와 GA4 추정 고객 정보를 구분합니다.'),
                 ('연령',age,'쇼핑라운지 이용 고객 기준. 소수 고객 정보는 비공개입니다.')]
    elif kind=='Android/iOS':
        os=os_profile(cfg,token,start,end)
        print_compact_table('운영체제별 방문·구매',os,15)
        results=[('OS별 이용·구매',os,'Android / iOS / 기타 / 미확인 모두 포함')]
    elif kind in ('멤버십 등급','로그인 유형'):
        field=fields.get('grade' if kind=='멤버십 등급' else 'login')
        if kind=='멤버십 등급':
            grade_uv,grade_total,grade_note=grade_uv_report(cfg,token,start,end,meta,fields)
            if grade_total:
                a,b=st.columns(2)
                with a:st.metric('총 사용자',human_number(grade_total['totalUsers'])+'명' if grade_total['totalUsers'] is not None and grade_total['totalUsers']>=10 else '조회 불가/비공개')
                with b:st.metric('활성 사용자',human_number(grade_total['activeUsers'])+'명' if grade_total['activeUsers'] is not None and grade_total['activeUsers']>=10 else '조회 불가/비공개')
            print_compact_table('멤버십 등급별 UV',grade_uv,25)
            st.caption(grade_note+' · GA4 탐색 보고서의 고객 선택 조건에 따라 수치가 달라질 수 있습니다.')
            results.append(('등급별 UV',grade_uv,grade_note))
            field=fields.get('grade')
        d=cohort_by_dimension(cfg,token,start,end,field,kind,'KT멤버십 회원 정보') if field else None
        if d is None:st.info('회원 정보가 등록되지 않았거나 선택 기간의 이용·구매 기록에서 확인되지 않습니다.')
        else:print_compact_table(kind+'별 고객 성과',d,35)
        results.append((kind+'별 이용·구매',d,'기록된 KT멤버십 회원 정보 기준. 소수 고객 정보는 비공개입니다.'))
    elif kind=='신규·재방문':
        st.caption('신규·재방문은 KT멤버십 전체 이용 이력 기준입니다. 쇼핑라운지 첫 방문과는 다를 수 있습니다.')
        d=cohort_by_dimension(cfg,token,start,end,'newVsReturning','신규·재방문','GA4 분류')
        print_compact_table('신규·재방문 고객 현황',d,10)
        results=[('신규·재방문 이용·구매',d,'KT멤버십 전체 이용 이력 기준. 쇼핑라운지 첫 방문과는 다릅니다.')]
    else:
        st.warning('재구매율은 고객별 과거 구매 기록이 연결되어야 확인할 수 있습니다.')
        st.markdown('**재구매 고객:** 선택 기간에 구매했고 과거 이력까지 포함해 누적 2회 이상 구매한 고객입니다.')
        st.caption('과거 주문 내역과 동일 고객의 구매 기록을 연결할 수 있는 데이터가 필요합니다. 연결 후 재구매 고객 수와 재구매율을 표시할 수 있습니다.')
        results=[('재구매 지표 수집 필요 항목',pd.DataFrame([
             {'항목':'고객 식별키','상태':'연결 필요'},
             {'항목':'거래 ID 및 구매 시각','상태':'연결 필요'},
             {'항목':'전체 과거 구매 이력','상태':'연결 필요'},
             {'항목':'재구매 판정','상태':'누적 2회 이상 + 조회 기간 구매'}]),'데이터 준비 현황 · 실제 고객 로그 아님')]
    st.caption('고객 특성별 방문과 구매는 각각 집계합니다. 같은 고객의 방문·구매 연결이 확인되지 않아 전환율은 표시하지 않습니다.')
    full_data_tabs(results,start,end,'customers')


def click_data(cfg,token,start,end,meta,fields,strict_screen=False):
    """Only lounge-scoped, independently tagged click events, no Direct-only shortcut."""
    labels=[(k,fields.get(k)) for k in ('evt_page','evt_area','evt_label') if fields.get(k)]
    dims=[v for k,v in labels]
    if not dims or not field_is_available(meta,'eventCount'):
        return None
    scope=[shop_filter()]
    if fields.get('evt_page') and not strict_screen:
        scope.append(f_contains(fields['evt_page'],'쇼핑라운지'))
    filt={'orGroup':{'expressions':scope}} if len(scope)>1 else scope[0]
    filt=f_and(f_eq('eventName','click_event'),filt)
    d,_=safe_query(cfg,token,start,end,dims,['eventCount','activeUsers'],filt,
                   limit=10000,sort='eventCount',show_error=False)
    if d is None or d.empty:return None
    for k,v in labels:d[k]=d[v].fillna('').astype(str)
    for k in ('evt_page','evt_area','evt_label'):
        if k not in d:d[k]=''
    def category(r):
        s=' '.join(str(r[x]) for x in ('evt_area','evt_label','evt_page')).lower()
        if any(k in s for k in ('팝업','popup','pop-up')):return '팝업'
        if any(k in s for k in ('gnb','하단','바텀','footer')):return 'GNB·하단메뉴'
        if any(k in s for k in ('배너','banner','bnr')):return '배너'
        if any(k in s for k in ('기획전','promotion','event')):return '기획전'
        if any(k in s for k in ('검색','search')):return '검색'
        if any(k in s for k in ('상품','product','item')):return '상품'
        if any(k in s for k in ('메뉴','탭','tab','category')):return '메뉴·카테고리'
        return '미분류'
    d['분류']=d.apply(category,axis=1)
    d['클릭 대상']=d[['evt_page','evt_area','evt_label']].apply(
        lambda r:' · '.join(str(v) for v in r if not empty_label(v)),axis=1)
    d['클릭 대상']=d['클릭 대상'].replace('', '대상 미식별')
    d=d.rename(columns={'eventCount':'클릭 수','activeUsers':'클릭 고객 수'})
    return d[['분류','클릭 대상','클릭 수','클릭 고객 수','evt_page','evt_area','evt_label']]


def visitor_hours(cfg,token,start,end,meta):
    if not field_is_available(meta,'hour','activeUsers','sessions','transactions',GROSS_REVENUE):
        return None
    grouped=batch_reports(cfg,token,[
        report_payload(start,end,['hour'],['activeUsers','sessions'],VISIT_FILTER,limit=30),
        report_payload(start,end,['hour'],['transactions',GROSS_REVENUE],order_filter(),limit=30)
    ])
    if grouped is not None:
        v,p=grouped
    else:
        v=optional_report(cfg,token,start,end,meta,['hour'],['activeUsers','sessions'],VISIT_FILTER,limit=30)
        p=optional_report(cfg,token,start,end,meta,['hour'],['transactions',GROSS_REVENUE],order_filter(),limit=30)
    if v is None or p is None:return None
    # Missing hour on a valid report is 0 for that *report*, not for an API failure.
    base=pd.DataFrame({'hour':[f'{i:02}' for i in range(24)]})
    return base.merge(v,on='hour',how='left').merge(p,on='hour',how='left').fillna(0)


def traffic_page(cfg,token,start,end,fields,meta):
    st.subheader('유입·클릭 분석')
    kind=st.segmented_control('분석 구분',['유입 경로','전체 클릭','마케팅 캠페인'],
                              default='유입 경로',key='v10_traffic_kind') or '유입 경로'
    entries=[]
    if kind=='유입 경로':
        st.caption('유입 경로는 고객이 어떤 매체를 통해 방문했는지 나타냅니다. Direct(직접 유입), Unassigned(미분류)는 특정 앱 버튼이나 MMS로 구분하지 않습니다.')
        d=optional_report(cfg,token,start,end,meta,['sessionSourceMedium'],['activeUsers','sessions'],VISIT_FILTER,limit=500)
        channel=optional_report(cfg,token,start,end,meta,['sessionDefaultChannelGroup'],['activeUsers','sessions'],VISIT_FILTER,limit=500)
        if d is not None and not d.empty:
            st.markdown('#### 유입 소스·매체 TOP 20')
            bar(d.sort_values('sessions',ascending=False),'sessionSourceMedium','sessions',n=20,h=420)
        hours=visitor_hours(cfg,token,start,end,meta)
        if hours is not None:
            st.markdown('#### 시간대별 방문 고객·세션·구매')
            selected=st.selectbox('시간대 그래프 지표',['방문 고객 수','세션 수','구매 건수','구매금액'],key='v10_traffic_hour')
            metric={'방문 고객 수':'activeUsers','세션 수':'sessions','구매 건수':'transactions','구매금액':GROSS_REVENUE}[selected]
            fig=go.Figure(go.Bar(x=hours['hour'].astype(str)+'시',y=hours[metric],marker_color=BLUE))
            fig.update_traces(hovertemplate='%{x}<br>%{y:,.0f}<extra></extra>')
            fig.update_layout(height=300,margin=dict(l=4,r=6,t=12,b=8),paper_bgcolor='white',plot_bgcolor='white',
                              xaxis=dict(showgrid=False),yaxis=dict(gridcolor='#EDF1F7',tickformat=',.0f'),
                              font=dict(color='#536782'))
            st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False})
            st.caption('한 고객이 여러 시간대에 이용할 수 있어 시간대별 고객 수를 더하면 하루 전체 고객 수와 다를 수 있습니다.')
        entries=[('유입 소스·매체',d,'쇼핑라운지 방문 시 기록된 유입 출처와 매체'),
                 ('유입 채널',channel,'쇼핑라운지 방문 시 기록된 유입 경로'),
                 ('24시간 유입·구매',hours,'시간대별 방문 고객 수, 방문 횟수 및 주문완료 실적')]
    elif kind=='전체 클릭':
        d=click_data(cfg,token,start,end,meta,fields)
        if d is None:
            st.warning('쇼핑라운지에서 발생한 클릭을 구분할 수 없습니다. 다른 KT멤버십 화면의 클릭은 포함하지 않습니다.')
        else:
            areas=d.groupby('분류',as_index=False)['클릭 수'].sum().sort_values('클릭 수',ascending=False)
            items=d.groupby('클릭 대상',as_index=False)['클릭 수'].sum().sort_values('클릭 수',ascending=False)
            st.markdown('#### 영역별 클릭 TOP 20')
            bar(areas,'분류','클릭 수',n=20,h=360)
            st.markdown('#### 개별 클릭 대상 TOP 20')
            bar(items,'클릭 대상','클릭 수',n=20,h=390)
        st.info('방문 후 첫 클릭을 확인하려면 클릭 순서 기록이 필요합니다. 현재는 전체 클릭 횟수만 표시합니다.')
        entries=[('영역별 클릭',areas if d is not None else None,'쇼핑라운지 이벤트로 범위 확인된 클릭'),
                 ('개별 클릭 대상',items if d is not None else None,'같은 클릭 대상 이름이 중복될 수 있음'),
                 ('전체 클릭 상세',d,'쇼핑라운지에서 기록된 전체 클릭 내역')]
    else:
        st.caption('GA4에 기록된 캠페인명 기준입니다. MMS와 RCS를 나누려면 각 매체의 구분 정보가 필요합니다.')
        d=optional_report(cfg,token,start,end,meta,['sessionCampaignName'],['activeUsers','sessions'],VISIT_FILTER,limit=1000)
        purchase=optional_report(cfg,token,start,end,meta,['sessionCampaignName'],['transactions',GROSS_REVENUE],order_filter(),limit=1000)
        if d is not None and not d.empty:
            st.markdown('#### 캠페인 유입 세션 TOP 20')
            bar(d.sort_values('sessions',ascending=False),'sessionCampaignName','sessions',n=20,h=400)
        st.caption('캠페인별 방문과 구매를 따로 집계합니다. 동일 고객의 방문 후 구매가 확인되지 않으면 전환율은 표시하지 않습니다.')
        entries=[('캠페인별 유입',d,'쇼핑라운지 방문 시 기록된 캠페인'),
                 ('캠페인별 구매',purchase,'쇼핑라운지 주문완료 시 캠페인이 기록된 구매 실적')]
    full_data_tabs(entries,start,end,'traffic_'+kind)


def product_ids_and_names(df):
    if df is None or df.empty:return None
    c=df[['상품 ID','상품명']].dropna(subset=['상품 ID']).drop_duplicates('상품 ID')
    c['상품 ID']=c['상품 ID'].astype(str)
    return c


def item_demographic(cfg,token,start,end,meta,fields,item_id,kind):
    rows=[]
    options=[('KT멤버십 회원 정보',fields.get('gender' if kind=='성별' else 'age')),
             ('GA4 추정 인구통계','userGender' if kind=='성별' else 'userAgeBracket')]
    for source,dimension in options:
        if not dimension or not available_meta(meta,dimension):continue
        # The screen lookup identifies a lounge product detail by its screen name.
        filt_view=f_and(VISIT_FILTER,f_contains('unifiedScreenName','>상품상세>'+str(item_id)))
        v=optional_report(cfg,token,start,end,meta,[dimension],['activeUsers'],filt_view,limit=100)
        # Item-scoped dimension + user-scoped metric may not be compatible; do not impute missing values.
        filt_purchase=f_and(f_eq('eventName','purchase'),f_eq('itemId',str(item_id)))
        p=optional_report(cfg,token,start,end,meta,[dimension],['totalPurchasers'],filt_purchase,limit=100)
        if v is None and p is None:continue
        sub=pd.DataFrame()
        if v is not None:
            sub=v.rename(columns={dimension:'분류','activeUsers':'상품 상세 방문 고객 수'})
        if p is not None:
            p=p.rename(columns={dimension:'분류','totalPurchasers':'상품 구매 고객 수 · 전체 속성'})
            sub=sub.merge(p,on='분류',how='outer') if not sub.empty else p
        if sub.empty:continue
        # Two side-by-side panels share a source, not a joint user-level attribution.
        sub.insert(0,'정보 출처',source)
        sub.insert(1,'구분',kind)
        sub=category_safe(sub.rename(columns={'분류':kind}),kind)
        if sub is None:continue
        sub=sub.rename(columns={kind:'분류'})
        for col in ('상품 상세 방문 고객 수','상품 구매 고객 수 · 전체 속성'):
            if col in sub:sub.loc[sub[col]<10,col]=float('nan')
        rows.append(sub)
    return pd.concat(rows,ignore_index=True) if rows else None


def individual_product(cfg,token,start,end,fields,meta,catalog):
    choices=product_ids_and_names(catalog)
    if choices is None or choices.empty:
        st.info('상품 ID가 없어 개별 상품을 선택할 수 없습니다.');return []
    text_search=st.text_input('상품 검색',placeholder='상품명 또는 상품 ID 입력',key='v10_prod_search')
    if text_search.strip():
        choices=choices[choices['상품명'].astype(str).str.contains(text_search.strip(),case=False,regex=False)
                        |choices['상품 ID'].str.contains(text_search.strip(),regex=False)]
    if choices.empty:st.info('검색 결과가 없습니다.');return []
    choices=choices.head(500)
    index=st.selectbox('분석할 상품',range(len(choices)),format_func=lambda idx:
                       f"{choices.iloc[idx]['상품명']} · {choices.iloc[idx]['상품 ID']}",key='v10_product_selected')
    itemid=choices.iloc[index]['상품 ID']
    selected=catalog[catalog['상품 ID'].astype(str)==itemid]
    if not selected.empty:
        show_dataframe(selected.head(1),hide_index=True,use_container_width=True)
        st.caption('상품 구매 수량과 수익은 KT멤버십 전체 기준의 참고 수치입니다. 쇼핑라운지에서만 발생한 구매금액은 아닙니다.')
    st.markdown('#### 상품 상세 방문 고객 vs 구매 고객 · 성별/연령')
    st.caption('방문 고객은 쇼핑라운지 상품 상세 화면 기준, 구매 고객은 KT멤버십 전체의 해당 상품 구매 기준입니다.')
    genders=item_demographic(cfg,token,start,end,meta,fields,itemid,'성별')
    ages=item_demographic(cfg,token,start,end,meta,fields,itemid,'연령')
    a,b=st.columns(2)
    with a:print_compact_table('성별 · 상품 방문/구매',genders,25)
    with b:print_compact_table('연령 · 상품 방문/구매',ages,25)
    st.markdown('#### 상품 유입 경로 TOP 10')
    lists=optional_report(cfg,token,start,end,meta,['itemListName','itemId'],['itemsClickedInList'],
                          f_eq('itemId',str(itemid)),limit=1000,sort='itemsClickedInList')
    if lists is not None:
        lists=lists[~lists['itemListName'].astype(str).str.strip().str.lower().isin(MISSING)].copy()
    if lists is not None and not lists.empty:
        d=lists.groupby('itemListName',as_index=False)['itemsClickedInList'].sum().sort_values('itemsClickedInList',ascending=False)
        bar(d,'itemListName','itemsClickedInList',h=310,n=10)
        st.caption('고객이 어떤 상품 목록에서 상품을 눌렀는지 보여줍니다. 실제 상품 상세 화면 직전의 이동 경로와는 다를 수 있습니다.')
    else:
        d=None
        st.warning('이 상품을 클릭한 목록 정보가 없습니다. 정확한 유입 경로를 확인하려면 상품과 클릭 위치가 연결된 기록이 필요합니다.')
    return [('선택 상품 상세',selected,'쇼핑라운지 상품 상세 조회 및 KT멤버십 전체 상품 실적'),
            ('상품 방문·구매 고객 성별',genders,'방문은 쇼핑라운지, 구매는 KT멤버십 전체 기준. 소수 고객 정보는 비공개입니다.'),
            ('상품 방문·구매 고객 연령',ages,'같은 기준'),
            ('상품 목록 클릭 경로',d,'상품 목록별 상품 클릭 수. 실제 직전 방문 화면과는 다를 수 있습니다.')]


def search_results(cfg,token,start,end,meta):
    d=optional_report(cfg,token,start,end,meta,['searchTerm'],['eventCount','activeUsers'],
                      f_and(f_eq('eventName','view_search_results'),shop_filter()),limit=20000)
    if d is not None:
        d=d[~d['searchTerm'].astype(str).str.strip().str.lower().isin(MISSING)]
        d=d.sort_values('eventCount',ascending=False)
    return d


def products_page(cfg,token,start,end,fields,meta):
    st.subheader('상품·검색 분석')
    kind=st.segmented_control('분석 구분',['상품 분석','검색 분석','브랜드·카테고리'],
                              default='상품 분석',key='v10_products_kind') or '상품 분석'
    entries=[]
    if kind=='상품 분석':
        st.caption('상품을 선택하면 방문 고객, 구매 실적과 클릭 경로를 확인할 수 있습니다.')
        catalog,truncated=merged_product_catalog(cfg,token,start,end)
        if truncated:st.warning('조회 한도로 일부 상품만 표시될 수 있습니다. 등록된 전체 상품 목록은 아닙니다.')
        if catalog is None:
            st.error('상품 데이터 연결에 실패했습니다.')
        elif catalog.empty:
            st.info('선택 기간에 GA4에서 식별 가능한 상품이 없습니다.')
        else:
            entries=individual_product(cfg,token,start,end,fields,meta,catalog)
        entries.append(('GA4 식별 상품 전체 목록',catalog,'쇼핑라운지에서 조회된 상품과 KT멤버십 전체에서 기록된 상품을 구분합니다.'))
    elif kind=='검색 분석':
        d=search_results(cfg,token,start,end,meta)
        st.markdown('#### 인기 검색어 TOP 20')
        if d is not None and not d.empty:
            bar(d,'searchTerm','eventCount',n=20,h=420)
        else:st.info('선택 기간의 쇼핑라운지 검색어 기록을 확인할 수 없습니다.')
        st.markdown('#### 검색 결과 없음 TOP 20')
        st.info('검색 결과가 없었던 검색어를 구분하는 기록이 확인되지 않아 순위를 표시하지 않습니다.')
        entries=[('검색어 전체',d,'쇼핑라운지에서 검색한 검색어. 검색 결과가 0건인 경우를 의미하지 않습니다.')]
    else:
        st.caption('브랜드·카테고리 실적은 KT멤버십 전체 기준입니다. 쇼핑라운지 단독 실적은 아닙니다.')
        mode=st.segmented_control('기준',['조회 수량','구매금액'],default='조회 수량',key='v10_brand_sort') or '조회 수량'
        metric='itemsViewed' if mode=='조회 수량' else 'itemRevenue'
        d_brand=optional_report(cfg,token,start,end,meta,['itemBrand'],['itemsViewed','itemsPurchased','itemRevenue'],None,limit=10000)
        d_cat=optional_report(cfg,token,start,end,meta,['itemCategory'],['itemsViewed','itemsPurchased','itemRevenue'],None,limit=10000)
        for title,dim,d in [('브랜드', 'itemBrand',d_brand),('카테고리','itemCategory',d_cat)]:
            st.markdown('#### '+title+' TOP 20 · '+mode)
            if d is not None:
                d=d[~d[dim].astype(str).str.strip().str.lower().isin(MISSING)].sort_values(metric,ascending=False)
            if d is not None and not d.empty:bar(d,dim,metric,n=20,h=400)
            else:st.info(title+' 분류 데이터가 없어요.')
            if title=='브랜드':d_brand=d
            else:d_cat=d
        entries=[('브랜드 전체',d_brand,'KT멤버십 전체 브랜드별 상품 실적'),
                 ('카테고리 전체',d_cat,'KT멤버십 전체 카테고리별 상품 실적')]
    full_data_tabs(entries,start,end,'products_'+kind)


def promotions_page(cfg,token,start,end,fields,meta):
    st.subheader('기획전·화면 분석')
    kind=st.segmented_control('분석 구분',['기획전 인기 순위','화면 조회 순위'],
                              default='기획전 인기 순위',key='v10_promotions_kind') or '기획전 인기 순위'
    all_pages,raw=page_data(cfg,token,start,end)
    if all_pages is None or all_pages.empty:
        st.warning('쇼핑라운지 화면 데이터를 조회하지 못했습니다.')
        full_data_tabs([(kind,None,'쇼핑라운지 화면')],start,end,'pages');return
    if kind=='기획전 인기 순위':
        sub=all_pages[all_pages['페이지 유형']=='기획전'].copy()
        if sub.empty:
            st.info('이 기간에 식별 가능한 기획전이 없습니다.')
        else:
            sub['기획전 ID']=sub['unifiedScreenName'].map(promotion_id)
            mode=st.segmented_control('순위 기준',['방문 고객 수','조회수'],default='방문 고객 수',key='v10_promo_sort') or '방문 고객 수'
            metric='activeUsers' if mode=='방문 고객 수' else 'screenPageViews'
            sub=sub.sort_values(metric,ascending=False)
            st.markdown('#### 기획전 '+mode+' TOP 20')
            bar(sub,'unifiedScreenName',metric,n=20,h=480)
        entries=[('기획전 전체',sub,'기획전별 방문 고객 수와 조회수. 여러 기획전을 본 고객은 중복될 수 있습니다.')]
    else:
        sub=all_pages.sort_values('screenPageViews',ascending=False)
        st.markdown('#### 쇼핑라운지 화면 조회수 TOP 20')
        bar(sub,'unifiedScreenName','screenPageViews',n=20,h=480)
        st.caption('화면을 본 횟수 기준입니다.')
        entries=[('전체 화면별 조회',sub,'쇼핑라운지 화면별 조회수 및 이용 고객 수')]
    full_data_tabs(entries,start,end,'promotions_'+kind)


def stage_event_counts(cfg,token,start,end,meta):
    # These numbers are NOT a funnel. Do not derive drop-off from them.
    options=[('① 쇼핑라운지 방문',VISIT_FILTER),
             ('② 상품 상세 조회',f_and(VISIT_FILTER,f_contains('unifiedScreenName','>상품상세>')))]
    cart=detect_cart_step(cfg,token,start,end,meta)
    progress=cart or detect_checkout_step(cfg,token,start,end,meta)
    if progress:
        options.append(('③ '+progress['name'], f_and(f_eq('eventName',progress['event']),
                        f_contains('unifiedScreenName',progress['value']))))
    options.append(('④ 구매 완료' if progress else '③ 구매 완료',order_filter()))
    grouped=batch_reports(cfg,token,[report_payload(start,end,[],['activeUsers'],filt)
                                      for _,filt in options])
    rows=[]
    for i,(name,filter_) in enumerate(options):
        if grouped is not None:
            df=grouped[i]
        else:
            df,_=safe_query(cfg,token,start,end,[],['activeUsers'],filter_,show_error=False)
        rows.append({'단계':name,'단계 이벤트 활성 고객 수':one(df,'activeUsers'),
                     '단계별 전환율':'검증 필요','단계별 이탈률':'검증 필요'})
    return pd.DataFrame(rows)


def stage_by_dimension(cfg,token,start,end,meta,fields,dim):
    results=[]
    scopes=[('상품 상세 조회',f_and(VISIT_FILTER,f_contains('unifiedScreenName','>상품상세>'))),
            ('주문 진행',f_and(f_eq('eventName','begin_checkout'),shop_filter())),
            ('구매 완료',order_filter())]
    if not field_is_available(meta,dim,'activeUsers'):
        return None
    grouped=batch_reports(cfg,token,[report_payload(start,end,[dim],['activeUsers'],filt,limit=80)
                                      for _,filt in scopes])
    for i,(label,filter_) in enumerate(scopes):
        d=grouped[i] if grouped is not None else optional_report(
            cfg,token,start,end,meta,[dim],['activeUsers'],filter_,limit=80)
        if d is None:continue
        d=d.rename(columns={dim:'고객 구분','activeUsers':'활성 고객 수'})
        d['단계']=label
        d.loc[d['활성 고객 수']<10,'활성 고객 수']=float('nan')
        results.append(d)
    return pd.concat(results,ignore_index=True) if results else None


def detect_cart_step(cfg,token,start,end,meta):
    """Detect a verifiable cart step instead of silently substituting checkout.

    The property may not collect `add_to_cart`. Prefer a lounge-tagged
    add_to_cart event, otherwise a lounge cart *screen view*, which is labelled
    differently. A cart screen view does not prove an item was added to cart.
    """
    candidates=[
        ('장바구니 담기', f_and(f_eq('eventName','add_to_cart'),shop_filter()),
         {'name':'장바구니 담기','event':'add_to_cart','field':'unifiedScreenName','value':LOUNGE_TITLE}),
        ('장바구니 화면 조회', f_and(VISIT_FILTER,f_contains('unifiedScreenName','장바구니')),
         {'name':'장바구니 화면 조회','event':'screen_view','field':'unifiedScreenName','value':'장바구니'}),
    ]
    for label,filter_,details in candidates:
        if not field_is_available(meta,'eventCount'):
            break
        observed,_=safe_query(cfg,token,start,end,[],['eventCount'],filter_,show_error=False)
        if observed is not None and (one(observed,'eventCount') or 0)>0:
            return details
    return None


def detect_checkout_step(cfg,token,start,end,meta):
    """Fallback only to an OBSERVED checkout behavior, or no middle step."""
    if not field_is_available(meta,'eventCount'):
        return None
    possibilities=[
        ('주문 진행', 'begin_checkout', LOUNGE_TITLE,
         f_and(f_eq('eventName','begin_checkout'),shop_filter())),
        ('주문서 입력 화면 조회', 'screen_view', '>주문>주문서입력',
         f_and(VISIT_FILTER,f_contains('unifiedScreenName','>주문>주문서입력'))),
    ]
    for label,event,keyword,filter_ in possibilities:
        observed,_=safe_query(cfg,token,start,end,[],['eventCount'],filter_,show_error=False)
        if observed is not None and (one(observed,'eventCount') or 0)>0:
            return {'name':label,'event':event,'field':'unifiedScreenName','value':keyword}
    return None


def _funnel_step_filter(event_name,field_name,value,match_type='CONTAINS'):
    return {'andGroup':{'expressions':[
        {'funnelEventFilter':{'eventName':event_name}},
        {'funnelFieldFilter':{'fieldName':field_name,
          'stringFilter':{'matchType':match_type,'value':value}}}
    ]}}


def _parse_ordered_funnel_response(response,step_names):
    """Extract actual, non-duplicated funnel user counts; never infer zero rows."""
    result=response.get('funnelTable') or {}
    dims=[x.get('name') for x in result.get('dimensionHeaders',[])]
    metrics=[x.get('name') for x in result.get('metricHeaders',[])]
    if 'funnelStepName' not in dims or 'activeUsers' not in metrics:
        return None,'구매 단계별 고객 수를 가져오지 못했습니다.'
    di=dims.index('funnelStepName');mi=metrics.index('activeUsers')
    counts={}
    for row in result.get('rows',[]):
        dv=row.get('dimensionValues',[]);mv=row.get('metricValues',[])
        if len(dv)<=di or len(mv)<=mi:continue
        title=str(dv[di].get('value',''))
        matched=re.match(r'^\s*(\d+)\.',title)
        if matched:
            position=int(matched.group(1))
        else:
            # Google documents one-based funnel step names. Allow name-only
            # response labels for compatibility, with no guessed row order.
            position=next((i for i,name in enumerate(step_names,1) if name==title),None)
        if position is None or not 1<=position<=len(step_names):continue
        try:count=float(mv[mi].get('value',''))
        except (ValueError,TypeError):continue
        if count<0:continue
        counts[position]=None if 0<count<10 else count
    if not counts.get(1):
        return None,'방문 고객 수를 확인할 수 없거나 10명 미만으로 공개할 수 없습니다.'
    data=[]
    for position,name in enumerate(step_names,1):
        current=counts.get(position)
        previous=counts.get(position-1) if position>1 else None
        if position==1:
            conv,drop,abandoned=100.0,None,None
        elif current is not None and previous is not None and previous>0:
            conv=100*current/previous
            abandoned=max(0,previous-current)
            drop=100*abandoned/previous
        else:
            conv,drop,abandoned=None,None,None
        data.append({'단계':name,'순차 진입 고객 수':current,
                     '직전 단계 전환율 (%)':conv,'직전 단계 미진행 고객 수':abandoned,
                     '직전 단계 이탈률 (%)':drop})
    return pd.DataFrame(data),None


def ordered_funnel_report(cfg,token,start,end,page1_field,meta=None):
    """Ordered GA4 user funnel; NOT guaranteed to be within the same session.

    Automatically include the cart step only when the property provides a
    lounge-scoped cart event or screen view in the selected period. If absent,
    retain the old checkout funnel with an accurate step label.
    """
    cart=detect_cart_step(cfg,token,start,end,meta) if meta else None
    first=( _funnel_step_filter('screen_view',page1_field,LOUNGE_TITLE,'EXACT')
            if page1_field else _funnel_step_filter('screen_view','unifiedScreenName',LOUNGE_TITLE))
    steps=[('방문',first),
           ('상품 상세',_funnel_step_filter('screen_view','unifiedScreenName','>상품상세>'))]
    checkout=detect_checkout_step(cfg,token,start,end,meta) if meta and not cart else None
    progress=cart or checkout
    if progress:
        steps.append((progress['name'],_funnel_step_filter(progress['event'],progress['field'],progress['value'])))
    steps.append(('구매 완료',_funnel_step_filter('purchase','unifiedScreenName',PURCHASE_TITLE)))

    def send(configured_steps):
        payload={'dateRanges':[{'startDate':str(start),'endDate':str(end)}],
                 'funnel':{'isOpenFunnel':False,'steps':[
                      {'name':name,'filterExpression':filt} for name,filt in configured_steps]},
                 'limit':'20'}
        return api(cfg,token,':runFunnelReport',payload,alpha=True)

    try:
        response=send(steps)
        result,error=_parse_ordered_funnel_response(response,[x[0] for x in steps])
        # Some installations register page depth but don't populate it on
        # screen_view. Retry once with the built-in screen name when necessary.
        if result is None and page1_field:
            steps[0]=('방문',_funnel_step_filter('screen_view','unifiedScreenName',LOUNGE_TITLE))
            response=send(steps)
            result,error=_parse_ordered_funnel_response(response,[x[0] for x in steps])
    except (GAError,TypeError,ValueError,KeyError) as exc:
        return None,'구매 단계별 고객 수 조회 실패 · '+str(exc)[:150],cart
    return result,error,cart


def funnel_values(frame):
    return [None if pd.isna(x) else float(x) for x in frame['순차 진입 고객 수']]


def funnel_pct(n,d):
    return '—' if n is None or d is None or d<=0 or n>d else whole_percent(100*n/d)


def render_journey(frame):
    if frame is None or frame.empty:return False
    values=funnel_values(frame)
    paths=['<circle cx="12" cy="7" r="3"/><path d="M5 21v-3a7 7 0 0 1 14 0v3"/>','<circle cx="10" cy="10" r="6"/><path d="m15 15 6 6"/>','<path d="M2 3h3l3 12h11l3-9H6"/><circle cx="9" cy="20" r="1"/><circle cx="18" cy="20" r="1"/>','<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>']
    def pct(n,d):
        return '—' if n is None or d is None or d<=0 or not 0<=n<=d else f'{100*n/d:.2f}%'
    parts=[]
    for i,(name,n) in enumerate(zip(frame['단계'],values)):
        icon=paths[-1] if i==len(values)-1 else paths[min(i,2)]
        previous='최초 진입' if i==0 else '→ 직전 단계 전환 '+pct(n,values[i-1])
        parts.append(f'<div class="ga-journey-stage"><div class="ga-journey-icon"><svg viewBox="0 0 24 24" aria-hidden="true">{icon}</svg></div><div class="ga-journey-name">{html.escape(str(name))}</div><div class="ga-journey-value">{human_number(n)}{"명" if n is not None else ""}</div><div class="ga-journey-meta">방문 대비 {pct(n,values[0])}<br>{previous}</div></div>')
    st.markdown(f'<div class="ga-journey" style="--steps:{len(values)}">'+''.join(parts)+'</div>'+f'<div class="ga-journey-total"><span>최종 구매 전환율 · 선택 기간 방문 후 구매 기준</span><strong>{pct(values[-1],values[0])}</strong></div>',unsafe_allow_html=True)
    return True


def render_ordered_funnel_chart(frame):
    if frame is None or frame.empty:return False
    values=funnel_values(frame); names=frame['단계'].tolist()
    render_journey(frame)
    st.markdown('#### 단계별 계단형 퍼널')
    colors=['#172E50','#305687','#658CBE','#A2BBDE']
    details=[]; valid=[]
    for i,n in enumerate(values):
        prev=values[i-1] if i else None
        ok=i>0 and prev is not None and n is not None and prev>0 and 0<=n<=prev
        rate=100*n/prev if ok else None
        lost=prev-n if ok else None
        if ok:valid.append((100-rate,f'{names[i-1]} → {names[i]}'))
        details.append([human_number(n),funnel_pct(n,values[0]),funnel_pct(n,prev),human_number(lost),whole_percent(100-rate) if ok else '—'])
    fig=go.Figure(go.Bar(x=list(range(len(names))),y=values,width=.68,
        marker_color=[colors[min(i,len(colors)-1)] for i in range(len(names))],
        text=[human_number(n)+'명' if n is not None else '' for n in values],textposition='outside',cliponaxis=False,
        customdata=details,hovertemplate='고객 수 %{customdata[0]}명<br>방문 대비 %{customdata[1]}<br>직전 단계 전환율 %{customdata[2]}<br>이탈 고객 %{customdata[3]}명<br>이탈률 %{customdata[4]}<extra></extra>'))
    for i in range(len(values)-1):
        if values[i] is not None and values[i+1] is not None:
            fig.add_shape(type='path',path=f'M {i+.34},{values[i]} H {i+.5} V {values[i+1]} H {i+.66}',line=dict(color='#91A6C2',width=1.5,dash='dot'))
    for i,n in enumerate(values):
        if n is None:fig.add_annotation(x=i,y=0,text='조회 불가',showarrow=False,yshift=12)
    top=max([n for n in values if n is not None]+[1])
    fig.update_layout(height=350,margin=dict(l=12,r=12,t=35,b=20),showlegend=False,
        xaxis=dict(tickmode='array',tickvals=list(range(len(names))),ticktext=[f'{html.escape(str(name))}<br>{funnel_pct(n,values[0])}' for name,n in zip(names,values)],fixedrange=True),
        yaxis=dict(range=[0,top*1.22],tickformat=',.0f',gridcolor='#E9EFF7',fixedrange=True),
        paper_bgcolor='white',plot_bgcolor='white',font=dict(color='#294A7B'),hoverlabel=dict(bgcolor='#111D35',font_color='white'))
    st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False},key='cb_step_funnel')
    if valid:
        rate,label=max(valid)
        st.info(f'조회 가능한 구간 중 최대 이탈률: {label} · {whole_percent(rate)}')
    return True


def conversion_page(cfg,token,start,end,fields,meta):
    st.subheader('구매 전환 분석')
    st.caption('쇼핑라운지 방문부터 상품 상세 조회, 장바구니/주문 진행, 구매 완료까지 고객 흐름을 확인합니다.')
    st.warning('그래프는 선택 기간에 각 단계를 순서대로 이용한 고객 기준입니다. 한 고객이 여러 번의 방문에 걸쳐 구매를 완료했을 수 있으며, 한 번의 방문 기준 전환율은 아닙니다.')
    st.markdown('#### 단계별 전환·이탈 현황')
    st.caption('선택 기간에 실제 기록된 구매 단계만 표시합니다.')
    sequential,reason,cart=ordered_funnel_report(cfg,token,start,end,fields.get('page1'),meta)
    if cart:
        st.success(f'장바구니 단계 확인: {cart["name"]} · 장바구니 화면 조회는 실제 상품 담기와 다릅니다.')
    else:
        st.info('장바구니 기록이 없으면 주문 진행 또는 주문서 화면을 대신 표시합니다. 해당 기록도 없으면 중간 단계를 표시하지 않습니다.')
    if sequential is None:
        st.info('구매 흐름 그래프를 표시할 수 없습니다. '+str(reason or '수집 정보 확인이 필요합니다.'))
    else:
        render_ordered_funnel_chart(sequential)
        st.caption('막대는 각 단계까지 도달한 고객 수입니다. 마우스를 올리면 직전 단계 전환율과 이탈률을 볼 수 있습니다. 장바구니 화면 조회는 상품을 담은 횟수와 다릅니다.')
        print_compact_table('순차 퍼널 전체 단계 집계',sequential,10)
    st.markdown('#### 단계별 이벤트 참여 고객 · 참고')
    stage=stage_event_counts(cfg,token,start,end,meta)
    show_dataframe(stage,hide_index=True,use_container_width=True)
    st.caption('각 단계를 이용한 고객 수를 따로 집계한 참고 표입니다. 이 수치로 전환율이나 이탈률을 계산할 수 없습니다.')
    st.markdown('#### 고객 특성별 단계 실적 · 참고')
    cat=st.segmented_control('고객 구분',['성별','연령','Android/iOS'],default='성별',key='v10_funnel_kind') or '성별'
    if cat=='Android/iOS':
        field='operatingSystem'
    else:
        field=fields.get('gender' if cat=='성별' else 'age')
    dim_table=stage_by_dimension(cfg,token,start,end,meta,fields,field) if field else None
    print_compact_table(cat+'별 단계 고객 수',dim_table,35)
    st.markdown('#### 운영지원팀 확인이 필요한 데이터')
    st.caption('한 번의 방문 중 이동한 순서와 구매까지 연결된 고객 기록이 필요합니다. 연결되면 동일 방문 기준 전환율을 확인할 수 있습니다. 개인별 기록은 대시보드에 공개하지 않습니다.')
    full_data_tabs([('GA4 순차 퍼널',sequential,'선택 기간에 단계를 순서대로 이용한 고객 수. 한 번의 방문 기준은 아닙니다.'),
                    ('단계별 집계',stage,'각 단계별 이용 고객 수. 전환율과 이탈률은 아닙니다.'),
                    (cat+'별 단계 집계',dim_table,'고객 특성별 각 단계 이용 고객 수. 소수 고객 정보는 비공개입니다.')],
                   start,end,'conversion_'+cat)




# ─────────────────────────────────────────────────────────────────────────────
# 종합 현황(표) · 비슷하게 보이는 신규/구매 고객 지표를 명확하게 구분
#   - KT멤버십 회원가입 이벤트: sign_up (속성 전체; 실제 가입 이벤트인지 검증 필요)
#   - 쇼핑라운지 최초 이용 / 첫 구매 / 누적 재구매: 과거 사용자별 이력 필요.
#     GA4 Data API 집계만으로 확인할 수 없으므로 임의 숫자 생성 금지.
#   - 일별 구매 전환율: 해당 하루의 방문 -> 구매 고객 퍼널로 계산.
# ─────────────────────────────────────────────────────────────────────────────
OVERVIEW_TABLE_COLUMNS = [
    '기간', '방문 고객 수', 'KT멤버십 신규 가입자 수',
    '쇼핑라운지 최초 이용 고객 수', '쇼핑라운지 첫 구매 고객 수',
    '쇼핑라운지 재구매 고객 수', 'GA4 첫 구매자 수 (주문완료 화면·참고)',
    '세션 수', '세션당 평균 화면 조회수',
    '평균 세션 시간', '이탈률 (%)', '구매 고객 수', '구매 건수',
    '구매 전환율 (%)', '주문금액 (원)'
]


def signup_reports(cfg, token, start, end):
    """Get event-scoped signup counts, NEVER the GA4 'newUsers' proxy.

    `sign_up` must be validated by the KT멤버십 analytics owner before its
    numbers are treated as definitive company registration records.  Empty
    current-period responses cannot distinguish no registrations from missing
    instrumentation, so only show 0 when the event has appeared historically.
    """
    event=f_eq('eventName','sign_up')
    begin=min(start, end-dt.timedelta(days=179))
    base=[report_payload(start,end,[],['totalUsers'],event),
          report_payload(start,end,['date'],['totalUsers'],event,limit=1000)]
    bundle=batch_reports(cfg,token,base)
    if bundle is None:
        bundle=[_ga_frame_or_none(cfg,token,start,end,[],['totalUsers'],event),
                _ga_frame_or_none(cfg,token,start,end,['date'],['totalUsers'],event)]
    if any(v is None for v in bundle):return (None,None,'GA4 가입 이벤트 조회 실패')
    total,by_day=bundle
    if not total.empty and not by_day.empty:
        return total,by_day,'가입 행동이 기록되었습니다. KT멤버십 가입 완료인지 확인이 필요합니다.'
    # Query historical event names: no evidence = not a trustworthy zero.
    older,_=safe_query(cfg,token,begin,end,['eventName'],['eventCount'],event,
                       show_error=False,limit=10)
    if older is None or older.empty:
        return None,None,'가입 행동 기록을 확인할 수 없습니다.'
    # Verified that the GA4 property has event instrumentation; zero is now
    # a legitimate observed period count (not an assumed 0 for an API failure).
    zero_total=pd.DataFrame([{'totalUsers':0}])
    zero_daily=pd.DataFrame(columns=['date','totalUsers'])
    return (total if not total.empty else zero_total), (by_day if not by_day.empty else zero_daily), '가입 행동이 기록되었습니다. KT멤버십 가입 완료인지 확인이 필요합니다.'


def _daily_funnel_payload(day, page1_field):
    """Closed, ordered same-day user funnel; not a same-session funnel."""
    if page1_field:
        first={'andGroup':{'expressions':[
            {'funnelEventFilter':{'eventName':'screen_view'}},
            {'funnelFieldFilter':{'fieldName':page1_field,
             'stringFilter':{'matchType':'EXACT','value':LOUNGE_TITLE}}}
        ]}}
    else:
        first={'andGroup':{'expressions':[
            {'funnelEventFilter':{'eventName':'screen_view'}},
            {'funnelFieldFilter':{'fieldName':'unifiedScreenName',
             'stringFilter':{'matchType':'CONTAINS','value':LOUNGE_TITLE}}}
        ]}}
    second={'andGroup':{'expressions':[
        {'funnelEventFilter':{'eventName':'purchase'}},
        {'funnelFieldFilter':{'fieldName':'unifiedScreenName',
         'stringFilter':{'matchType':'CONTAINS','value':PURCHASE_TITLE}}}
    ]}}
    return {'dateRanges':[{'startDate':day,'endDate':day}],
            'funnel':{'isOpenFunnel':False,'steps':[
                {'name':'쇼핑라운지 진입','filterExpression':first},
                {'name':'주문완료 구매','filterExpression':second}]},
            'limit':'10'}


def _daily_funnel_rate(response):
    """Only count users actually observed at both ordered funnel steps."""
    for section in ('funnelVisualization','funnelTable'):
        report=response.get(section,{}) or {}
        dimensions=[v.get('name') for v in report.get('dimensionHeaders',[])]
        metrics=[v.get('name') for v in report.get('metricHeaders',[])]
        if 'funnelStepName' not in dimensions or 'activeUsers' not in metrics:
            continue
        step_i=dimensions.index('funnelStepName')
        metric_i=metrics.index('activeUsers')
        observed={}
        for record in report.get('rows',[]):
            dimvals=record.get('dimensionValues',[])
            metvals=record.get('metricValues',[])
            if len(dimvals)<=step_i or len(metvals)<=metric_i:continue
            label=dimvals[step_i].get('value','')
            try:users=float(metvals[metric_i].get('value',''))
            except (ValueError,TypeError):continue
            if label.startswith('1.') or '쇼핑라운지 진입' in label:
                observed[1]=users
            elif label.startswith('2.') or '주문완료 구매' in label:
                observed[2]=users
        if 1 in observed and observed[1]>0:
            # A missing step 2 means zero purchasers only if step 1 exists and
            # the API returned valid step headers/rows.
            ratio=100.0*observed.get(2,0.0)/observed[1]
            return ratio if 0<=ratio<=100 else None
    return None


@st.cache_data(ttl=600,max_entries=40,show_spinner=False)
def cached_daily_funnel_rates(property_id,account_email,day_values,field,_token):
    """Parallel API lookups, memoized for 10 min, no Streamlit calls in threads.

    Day-by-day reports deliberately prevent a Dec 23 visit / Dec 24 purchase
    from being counted as a Dec 23 same-day conversion. Each day's result
    still describes a unique-user funnel, NOT proof of same GA4 session.
    """
    url=f'{ALPHA}/properties/{property_id}:runFunnelReport'
    def run(day):
        try:
            result=requests.post(url,
                headers={'Authorization':f'Bearer {_token}'},
                json=_daily_funnel_payload(day,field),timeout=25)
            if not result.ok:return day,None
            return day,_daily_funnel_rate(result.json())
        except (requests.RequestException,ValueError,TypeError,KeyError):
            return day,None
    results={}
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures=[pool.submit(run,d) for d in day_values]
        for item in as_completed(futures):
            day,value=item.result()
            results[day]=value
    return results


def _ga_frame_or_none(cfg,token,start,end,dimensions,metrics,filter_):
    try:
        data, _ = query(cfg,token,start,end,dimensions,metrics,filter_,limit=1000)
        return data
    except (GAError,ValueError,KeyError,TypeError):
        return None


def _table_source_reports(cfg,token,start,end,meta):
    """Fetch four mandatory + up to four optional reports; reuse GA4 10-min cache.

    firstTimePurchasers is a GA4 PROPERTY-level first-purchase measure scoped
    to events on the lounge order-complete screen; it is not proof of a
    customer's first-ever SHOPPING-LOUNGE order.
    """
    visit=['activeUsers','newUsers','sessions','screenPageViews']
    sale=['totalPurchasers','transactions',GROSS_REVENUE]
    dates=['date']
    scope=shop_filter()
    purchases=order_filter()
    base=[
        ([],visit,scope), (dates,visit,scope),
        ([],sale,purchases), (dates,sale,purchases),
    ]
    req=[report_payload(start,end,dd,mm,ff,limit=1000) for dd,mm,ff in base]
    frames=batch_reports(cfg,token,req)
    if frames is None:
        frames=[_ga_frame_or_none(cfg,token,start,end,dd,mm,ff) for dd,mm,ff in base]
    optional=['averageSessionDuration','bounceRate']
    if field_is_available(meta,*optional):
        ext=[([],optional,scope),(dates,optional,scope)]
        req=[report_payload(start,end,dd,mm,ff,limit=1000) for dd,mm,ff in ext]
        more=batch_reports(cfg,token,req)
        if more is None:
            more=[_ga_frame_or_none(cfg,token,start,end,dd,mm,ff) for dd,mm,ff in ext]
    else:more=[None,None]
    if field_is_available(meta,'firstTimePurchasers'):
        reference_specs=[([],['firstTimePurchasers'],purchases),
                         (dates,['firstTimePurchasers'],purchases)]
        reference_requests=[report_payload(start,end,dd,mm,ff,limit=1000)
                            for dd,mm,ff in reference_specs]
        first_buyers=batch_reports(cfg,token,reference_requests)
        if first_buyers is None:
            first_buyers=[_ga_frame_or_none(cfg,token,start,end,dd,mm,ff)
                          for dd,mm,ff in reference_specs]
    else:
        first_buyers=[None,None]
    return frames+more+first_buyers


def _table_num(frame_, field, default=None):
    if frame_ is None or frame_.empty or field not in frame_.columns:
        return default
    value=pd.to_numeric(frame_.iloc[0][field],errors='coerce')
    return float(value) if pd.notna(value) else default


def _table_duration(value):
    if value is None or pd.isna(value):return '—'
    seconds=max(0,int(round(float(value))))
    hours,remaining=divmod(seconds,3600)
    mins,secs=divmod(remaining,60)
    return f'{hours:02d}:{mins:02d}:{secs:02d}' if hours else f'{mins:02d}:{secs:02d}'


def _table_div(numerator,denominator,multiplier=1):
    if numerator is None or denominator is None or denominator<=0:return None
    return float(numerator)/float(denominator)*multiplier


def _table_day_key(v):
    value=str(v).strip()
    try:return pd.to_datetime(value,format='%Y%m%d').strftime('%Y-%m-%d')
    except (TypeError,ValueError):return ''


def build_overview_table(start,end,frames,overall_converted=None,
                         signup_frames=(None,None),daily_conversion=None):
    """Assemble aggregate date report without inventing lifetime cohorts."""
    visit_all,visit_days,sale_all,sale_days,session_all,session_days=frames[:6]
    first_buyer_all,first_buyer_days=(frames[6:8] if len(frames)>=8 else (None,None))
    signup_all,signup_days=signup_frames
    calendar=pd.DataFrame({'기간':pd.date_range(start,end,freq='D').strftime('%Y-%m-%d')})
    current=calendar.copy()
    groups=[(visit_days,['activeUsers','sessions','screenPageViews']),
            (sale_days,['totalPurchasers','transactions',GROSS_REVENUE]),
            (session_days,['averageSessionDuration','bounceRate']),
            (signup_days,['totalUsers']),
            (first_buyer_days,['firstTimePurchasers'])]
    for source,keys in groups:
        if source is None:
            for key in keys:current[key]=float('nan')
            continue
        if source.empty or 'date' not in source:
            for key in keys:
                current[key]=(float('nan') if key in ('averageSessionDuration','bounceRate') else 0.0)
            continue
        part=source.copy()
        part['기간']=part['date'].map(_table_day_key)
        part=part[part['기간'].ne('')].drop(columns=['date'])
        use=[key for key in keys if key in part.columns]
        if use:
            part=part[['기간']+use].drop_duplicates('기간')
            current=current.merge(part,on='기간',how='left')
        for key in keys:
            if key not in current:current[key]=float('nan')
            elif key not in ('averageSessionDuration','bounceRate'):
                current[key]=current[key].fillna(0)

    def build(day,totals=False):
        def raw(metric,source):
            return _table_num(source,metric) if totals else (
                float(day[metric]) if metric in day and pd.notna(day[metric]) else None)
        v_source=visit_all if totals else None
        p_source=sale_all if totals else None
        se_source=session_all if totals else None
        users=raw('activeUsers',v_source)
        sessions=raw('sessions',v_source)
        screens=raw('screenPageViews',v_source)
        buyers=raw('totalPurchasers',p_source)
        txs=raw('transactions',p_source)
        sales=raw(GROSS_REVENUE,p_source)
        duration=raw('averageSessionDuration',se_source)
        bounce=raw('bounceRate',se_source)
        signup=_table_num(signup_all,'totalUsers') if totals else (
            float(day['totalUsers']) if 'totalUsers' in day and pd.notna(day['totalUsers']) else None)
        first_buyer=_table_num(first_buyer_all,'firstTimePurchasers') if totals else (
            float(day['firstTimePurchasers']) if 'firstTimePurchasers' in day and pd.notna(day['firstTimePurchasers']) else None)
        conversion=overall_converted if totals else (daily_conversion or {}).get(str(day['기간']))
        return {
            '기간':'전체' if totals else str(day['기간']),
            '방문 고객 수':users,
            'KT멤버십 신규 가입자 수':signup,
            # These need user-level longitudinal history covering the entire
            # lounge. `newUsers` and `firstTimePurchasers` describe the GA4
            # property, and must NOT be mislabeled as lounge first activity.
            '쇼핑라운지 최초 이용 고객 수':None,
            '쇼핑라운지 첫 구매 고객 수':None,
            '쇼핑라운지 재구매 고객 수':None,
            'GA4 첫 구매자 수 (주문완료 화면·참고)':first_buyer,
            '세션 수':sessions,
            '세션당 평균 화면 조회수':_table_div(screens,sessions),
            '평균 세션 시간':_table_duration(duration),
            '이탈률 (%)':bounce*100 if bounce is not None else None,
            '구매 고객 수':buyers,
            '구매 건수':txs,
            '구매 전환율 (%)':conversion,
            '주문금액 (원)':sales,
        }
    total=build({},totals=True)
    daily_rows=[build(row) for row in current.to_dict('records')]
    day_count=len(calendar)
    avg={'기간':'일평균'}
    for name in OVERVIEW_TABLE_COLUMNS[1:]:
        if name in ('평균 세션 시간','이탈률 (%)','세션당 평균 화면 조회수'):
            avg[name]=total[name]
        elif name=='구매 전환율 (%)':
            # A ratio must not be arithmetically averaged across days.
            avg[name]=total[name]
        elif name in ('쇼핑라운지 최초 이용 고객 수','쇼핑라운지 첫 구매 고객 수',
                      '쇼핑라운지 재구매 고객 수'):
            avg[name]=None
        elif name in ('방문 고객 수','구매 고객 수'):
            avg[name]=(sum(r[name] for r in daily_rows)/day_count
                       if day_count and all(r[name] is not None for r in daily_rows) else None)
        else:
            avg[name]=(total[name]/day_count if total[name] is not None and day_count else None)
    return pd.DataFrame([total,avg]+list(reversed(daily_rows)),columns=OVERVIEW_TABLE_COLUMNS)


def _table_styler(df):
    """Number cells remain numeric so DataFrame sorting and Excel exports work."""
    compact=df.style.format({
        col:('{:.0f}%' if col.endswith('(%)') else '{:,.0f}')
        for col in df.select_dtypes(include='number').columns
    },na_rep='—')
    return compact.apply(lambda r:[
        ('background-color:#E8F0FF;color:#2B4B8D;font-weight:700' if r['기간']=='전체'
         else 'background-color:#F0F5FF;color:#425A81' if r['기간']=='일평균' else '')
        for _ in r],axis=1)


def overview_table_page(cfg,token,start,end,fields,meta):
    st.subheader('종합 현황 · 실적표')
    st.caption('전체 실적 → 일평균 → 최신 날짜순으로 표시합니다. 방문·가입·첫 이용·첫 구매를 각각 구분합니다.')
    st.info('쇼핑라운지 이용·구매와 KT멤버십 전체 회원가입은 집계 범위가 다릅니다. 가입 수는 실제 회원가입 완료로 확인되기 전까지 참고 수치입니다.')
    frames=_table_source_reports(cfg,token,start,end,meta)
    if frames[0] is None or frames[1] is None:
        st.error('쇼핑라운지 방문 실적을 가져오지 못했습니다. 조회되지 않은 값은 0으로 표시하지 않습니다.')
        return
    if frames[2] is None or frames[3] is None:
        st.warning('구매 실적을 가져오지 못해 일부 구매 항목이 비어 있을 수 있습니다.')
    signup_total,signup_daily,signup_status=signup_reports(cfg,token,start,end)
    linked=funnel(cfg,token,start,end,fields.get('page1'))
    conversion=100*linked[1]/linked[0] if linked and linked[0]>0 else None
    days=pd.date_range(start,end,freq='D').strftime('%Y-%m-%d').tolist()
    daily_rates={}
    with st.expander('일별 구매 전환율 조회 안내',expanded=False):
        st.write('날짜별로 쇼핑라운지에 방문해 같은 날 구매까지 이어진 고객의 비율입니다.')
        st.write('같은 날 방문과 구매를 연결한 고객 기준이며, 여러 번 방문했을 수도 있습니다. 날짜별로 조회하므로 계산에 시간이 걸릴 수 있습니다.')
    calculate=st.toggle('일별 구매 전환율 계산',value=len(days)<=7,key='ga105_daily_conversion',
                        help='날짜별 방문 후 구매 고객 비율을 조회합니다. 끄면 더 빠르게 볼 수 있습니다.')
    if calculate and len(days)<=31:
        with st.spinner('일별 구매 전환율을 계산하고 있습니다...'):
            daily_rates=cached_daily_funnel_rates(
                str(cfg['property']),str(cfg['service_account_info']['client_email']),
                tuple(days),fields.get('page1'),token)
    elif len(days)>31 and calculate:
        st.warning('일별 전환율은 31일 이내의 기간에서 조회할 수 있습니다. 전체 기간 전환율은 표시됩니다.')
    if not calculate and len(days)>7:
        st.caption('8일 이상 조회하면 속도를 위해 일별 전환율 계산이 기본으로 꺼집니다. 필요할 때 켜서 확인해 주세요.')
    data=build_overview_table(start,end,frames,overall_converted=conversion,
        signup_frames=(signup_total,signup_daily),daily_conversion=daily_rates)
    with st.expander('지표별 집계 기준 및 데이터 제한', expanded=False):
        st.caption('**회원가입 이벤트:** '+signup_status+' · 가입 행동을 기록한 고객 수 기준입니다.')
        if signup_total is not None:
            st.warning('현재 회원가입 수는 KT멤버십 전체에서 기록된 가입 행동입니다. 실제 가입 완료로 확인되기 전까지 참고 수치로 사용해 주세요.')
        st.caption('**GA4 첫 구매자(참고):** KT멤버십 전체에서 첫 구매를 했으며 쇼핑라운지 주문완료 기록이 있는 고객입니다. 쇼핑라운지에서 생애 처음 구매한 고객과는 다를 수 있습니다. 확인할 수 없는 값은 —로 표시합니다.')
        st.caption('**최초 이용·첫 구매·재구매:** 과거 쇼핑라운지 이용 및 구매 기록이 연결되어야 계산할 수 있습니다. 현재 확인할 수 없어 —로 표시합니다.')
        st.caption('**구매 전환율:** 전체는 선택 기간에 방문 후 구매한 고객 비율, 일별은 같은 날 방문 후 구매한 고객 비율입니다. 여러 번의 방문을 포함할 수 있습니다. 일평균 행에는 전체 기간 전환율을 표시합니다.')
    st.caption('단위: 명·건·원·% · 표를 좌우로 이동해 더 많은 지표를 확인할 수 있습니다.')
    visible=st.radio('실적표 표시 범위',['전체 지표','이용 지표','구매 지표'],horizontal=True,key='ga112_table_view')
    display=data
    if visible!='전체 지표':
        purchase_terms=('구매','주문','거래','객단가','전환')
        cols=[c for c in data.columns if c=='기간' or (any(t in c for t in purchase_terms)==(visible=='구매 지표'))]
        display=data[cols]
    st.caption('다운로드 파일에는 전체 지표가 포함됩니다.')
    st.dataframe(_table_styler(display),hide_index=True,use_container_width=True,
                 height=min(830,max(340,34*(len(data)+1))))
    st.caption('전체 고객 수는 같은 고객의 중복 방문을 제외해 따로 집계합니다. 일평균 고객 수는 날짜별 평균입니다. 평균 이용 시간과 이탈률에는 KT멤버십의 다른 화면 이용이 포함될 수 있습니다.')
    a,b=st.columns(2)
    with a:
        st.download_button('전체 실적표 엑셀 다운로드',excel_bytes(data),
            file_name=f'쇼핑라운지_종합현황표_{start}_{end}.xlsx',
            mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            use_container_width=True,key='ga105_table_excel')
    with b:
        export=data.copy()
        for name in export.select_dtypes(include='number').columns:
            export[name]=export[name].round(0).astype('Int64')
        st.download_button('전체 실적표 CSV 다운로드',export.to_csv(index=False).encode('utf-8-sig'),
            file_name=f'쇼핑라운지_종합현황표_{start}_{end}.csv',
            mime='text/csv',use_container_width=True,key='ga105_table_csv')


def choose_nav_page(menu):
    """Streamlit executes button callbacks *before* the next script run.

    Using an on_click callback avoids an extra st.rerun() and its overhead.
    """
    st.session_state['ga_nav_selected_v102']=menu


def render_sidebar_navigation():
    """High-contrast, grouped, keyboard-operable navigation for seven stable menus.

    Keep menu labels in MENUS to preserve the established handler mapping.
    State is not stored in query params and no analytics requests occur here.
    """
    with st.sidebar:
        st.markdown(
            '<div class="ga-brand">'
            '<div class="ga-brand-mark"><svg viewBox="0 0 28 35" aria-hidden="true"><path d="M4 12h20l2 19H2L4 12Z"/><path d="M9 14V9a5 5 0 0 1 10 0v5"/></svg></div>'
            '<div><div class="ga-brand-name">KT멤버십</div><div class="ga-brand-title">쇼핑라운지</div>'
            '<div class="ga-brand-sub">GA 탐색 보고서</div></div>'
            '</div>',unsafe_allow_html=True)

        # Keep a valid selection when migrating from the old v10 radio navigation.
        if st.session_state.get('ga_nav_selected_v102') not in MENUS:
            legacy=st.session_state.get('v10_menu')
            st.session_state['ga_nav_selected_v102']=legacy if legacy in MENUS else MENUS[0]
        chosen=st.session_state['ga_nav_selected_v102']
        for index,(name,description,icon,slug) in enumerate(NAV_CARDS):
            if index in (0,2):
                label='OVERVIEW' if index==0 else 'ANALYSIS'
                count='02' if index==0 else '05'
                st.markdown(
                    f'<div class="ga-sidebar-group"><span>{label}</span>'
                    f'<span class="ga-sidebar-count">{count}</span></div>',
                    unsafe_allow_html=True)
            menu=MENUS[index]
            active=(chosen==menu)
            style='active' if active else 'idle'
            with st.container(key=f'ga_nav_{style}_{slug}'):
                st.button(
                    NAV_CARDS[index][0],
                    icon=icon,
                    key=f'ga_nav_button_{slug}',
                    help=description,
                    on_click=choose_nav_page,
                    args=(menu,),
                    use_container_width=True)
                # 선택 메뉴 설명은 상단 헤더에 표시합니다.
                # 카드 안에 caption을 넣으면 레이아웃에서 글자가 삐져나올 수 있습니다.

        st.markdown('<div class="ga-sidebar-divider"></div>',unsafe_allow_html=True)
        st.markdown(
            '<div class="ga-sidebar-help">'
            '<span class="ga-sidebar-help-icon">ⓘ</span>'
            '<div><div class="ga-sidebar-help-heading">사용 방법</div>'
            '<div class="ga-sidebar-help-text">메뉴 선택 → 상단 기간 설정 → 상세 분석·다운로드</div>'
            '</div></div>',unsafe_allow_html=True)
    return chosen


def main():
    cfg=config()
    if cfg is None:
        st.error('Streamlit Secrets에서 서비스 계정 JSON 및 GA4 속성을 확인해 주세요.')
        st.caption('인증 키는 코드·GitHub·채팅에 넣지 마세요.')
        st.stop()
    try:
        token=active_token(cfg)
    except (GoogleAuthError,ValueError,TypeError,KeyError,requests.RequestException) as exc:
        st.error('GA4 서비스 계정 인증에 실패했습니다. 비밀 키·API 접근·GA4 조회 권한을 확인해 주세요.')
        st.caption(type(exc).__name__)
        st.stop()
    chosen=render_sidebar_navigation()
    # The table report uses a wider canvas, so key numbers fit on one line.
    if chosen==MENUS[1]:
        st.markdown('<style>.block-container{max-width:1900px!important;padding-left:1.3rem!important;padding-right:1.3rem!important}</style>',unsafe_allow_html=True)
    with st.sidebar:
        if st.button('최신 데이터 다시 조회',icon=':material/refresh:',
                     key='ga_nav_refresh_v102',use_container_width=True):
            st.session_state.pop('ga4_v6_cache',None)
            st.session_state.pop('ga4_v63_admin_cache',None)
            cached_api_request.clear()
            cached_daily_funnel_rates.clear()
            st.session_state['ga_refresh_notice']=True
            st.rerun()
        st.markdown(
            '<div class="ga-connection">'
            '<div class="ga-connection-line">GA4 데이터 연결</div>'
            '<div class="ga-connection-meta">읽기 전용 · 속성 '+html.escape(str(cfg['property']))+'</div>'
            '</div>',unsafe_allow_html=True)
    menu_idx=MENUS.index(chosen)
    st.markdown(
        '<div class="hero"><div class="hero-top">'
        '<span class="hero-eyebrow">SHOPPING LOUNGE&nbsp; | &nbsp;GA4 ANALYTICS</span>'
        '</div>'
        '<div class="header-title">'+html.escape(NAV_CARDS[menu_idx][0])+'</div>'
        '<div class="header-note">'+html.escape(NAV_HELP[menu_idx])+'</div>'
        '<div class="ga-property-badge">'
        '<span class="ga-property-dot"></span> GA4 · KT멤버십 속성 '
        +html.escape(str(cfg['property']))+'</div></div>',
        unsafe_allow_html=True)
    # A shared top-of-page period toolbar appears on every menu, before the data.
    start,end=choose_dates()
    if st.session_state.pop('ga_refresh_notice',False):
        st.toast('선택 기간 데이터를 새로 조회합니다.')
    with st.expander('지표 읽는 방법 · 데이터 유의사항', expanded=False):
        st.markdown('**방문 고객:** 쇼핑라운지에서 활동한 고객 · **구매:** 주문완료 화면에 기록된 구매')
        st.markdown('**구매 전환율:** 선택 기간에 방문 후 구매까지 이어진 고객의 비율. 여러 번의 방문에 걸쳐 구매했을 수 있습니다.')
        st.markdown('**— / 조회 불가:** 기록이 없거나 데이터를 확인할 수 없는 값으로, 실적이 0이라는 뜻은 아닙니다.')
        st.caption('전체 고객 수는 같은 고객의 중복 방문을 제외합니다. 앱 신규 이용과 회원가입은 서로 다른 지표입니다. 최신 실적은 늦게 반영될 수 있습니다.')
    try:
        meta=metadata(cfg,token)
    except GAError as e:
        st.error('GA4 필드 정보를 가져올 수 없습니다: '+str(e));st.stop()
    fields=info_fields(meta)
    handlers=[main_page,overview_table_page,customers_page,traffic_page,products_page,promotions_page,conversion_page]
    with st.spinner('선택한 메뉴의 분석 데이터를 조회하고 있습니다...'):
        handlers[MENUS.index(chosen)](cfg,token,start,end,fields,meta)
    with st.sidebar.expander('관리자용 · GA4 필드 진단',expanded=False):
        st.dataframe(pd.DataFrame([{'필드':k,'API 이름':v or '미등록/미확인'} for k,v in fields.items()]),
                     hide_index=True,use_container_width=True)
    st.caption('v11.21 · GA4 기준 · 다시 조회할 때 최대 10분 전 결과가 표시될 수 있습니다. 개인별 이용 기록은 포함하지 않습니다.')


if __name__=='__main__':
    main()
