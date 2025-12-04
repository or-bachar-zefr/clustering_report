import streamlit as st
import json
import csv
from typing import Optional, Union, List, Tuple, Dict, Any

try:
    from googletrans import Translator  # type: ignore

    _translator: Optional[Translator] = Translator()
except Exception:
    _translator = None

# Ensure consistent wide layout across environments
st.set_page_config(layout="wide")


@st.cache_data(show_spinner=False)
def translate_text(
    text: Optional[Union[str, List[str]]], dest: str = "en"
) -> Optional[Union[str, List[str]]]:
    # Cache translations to avoid repeated network calls causing UI delays
    if not text or _translator is None:
        return text
    try:
        if isinstance(text, list):
            results = _translator.translate(text, dest=dest)
            return [r.text for r in results]
        else:
            return _translator.translate(text, dest=dest).text
    except Exception:
        return text


def _parse_keywords(raw: Optional[str]) -> Optional[Union[str, List[str]]]:
    if not raw:
        return None
    s = raw.strip()
    # Try JSON-like list first
    try:
        if s.startswith("[") and s.endswith("]"):
            val = json.loads(s.replace("'", '"'))
            # Ensure it's a list of strings
            if isinstance(val, list):
                return [str(x).strip() for x in val if str(x).strip()]
            return [str(val)]
    except Exception:
        pass
    # Fallback: split by comma
    parts = [p.strip() for p in s.split(",")]
    parts = [p for p in parts if p]
    if not parts:
        return None
    return parts if len(parts) > 1 else parts[0]


def _parse_impressions(impressions_str: Optional[str]) -> int:
    try:
        return int(float(impressions_str)) if impressions_str is not None else 0
    except Exception:
        return 0


def _normalize_row(r: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    ch = r.get("cluster_headline")
    if not ch or ch.strip() == "":
        return None

    return {
        "id": r.get("id"),
        "title": r.get("title") or "",
        "url": r.get("url") or r.get("content_url") or "",
        "impressions": _parse_impressions(r.get("impressions")),
        "cluster": r.get("cluster"),
        "relevancy_score": r.get("relevancy_score"),
        "cluster_headline": ch.strip(),
        "cluster_summary": r.get("cluster_summary") or "",
        "keywords": _parse_keywords(r.get("keywords")),
    }


def _load_csv_rows(path: str) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            normalized = _normalize_row(r)
            if normalized:
                rows.append(normalized)
    return rows


def _collect_cluster_keywords(items: List[Dict[str, Any]]) -> List[str]:
    kw_set = []
    for i in items:
        kws = i.get("keywords")
        if isinstance(kws, list):
            kw_set.extend(kws)
        elif isinstance(kws, str) and kws:
            kw_set.append(kws)

    # Deduplicate while preserving order
    seen = set()
    kw_list = []
    for k in kw_set:
        if k not in seen:
            seen.add(k)
            kw_list.append(k)
    return kw_list


def _build_cluster(
    idx: int, headline: str, items: List[Dict[str, Any]]
) -> Dict[str, Any]:
    video_count = len(items)
    impressions_sum = sum(i.get("impressions", 0) for i in items)
    kw_list = _collect_cluster_keywords(items)

    return {
        "cluster_id": idx,
        "cluster_headline": headline,
        "cluster_summary": items[0].get("cluster_summary") or "",
        "video_count": video_count,
        "impressions_count": impressions_sum,
        "keywords": kw_list if kw_list else None,
        "contents": [
            {
                "content_url": i.get("url"),
                "title": i.get("title"),
                "impressions": i.get("impressions", 0),
                "keywords": i.get("keywords"),
            }
            for i in items
        ],
    }


def _group_by_cluster(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    clusters_map: Dict[str, List[Dict[str, Any]]] = {}
    for r in rows:
        clusters_map.setdefault(r["cluster_headline"], []).append(r)

    clusters: List[Dict[str, Any]] = []
    for idx, (headline, items) in enumerate(clusters_map.items(), start=1):
        clusters.append(_build_cluster(idx, headline, items))

    return clusters


@st.cache_data
def load_report(path: str = "pre_summaries.csv"):
    """
    Load and transform CSV into an in-memory "report" structure compatible with the UI.

    CSV columns expected (examples from attachment):
    - id
    - score
    - platform_content_id
    - title
    - url
    - impressions
    - cluster
    - relevancy_score
    - cluster_headline
    - cluster_summary
    - keywords
    - top_videos

    We will:
    - Filter out rows with empty/None cluster_headline
    - Group rows by cluster_headline
    - Build clusters list with metrics and contents
    """
    rows = _load_csv_rows(path)
    clusters = _group_by_cluster(rows)

    report = {
        "name": "Coke Turkey Trends Report",
        "start_datetime": "2025-08-01",
        "end_datetime": "2025-12-04",
        "platforms": ["META"],
        "overall_video_count": len(rows),
        "overall_impressions_count": sum(r.get("impressions", 0) for r in rows),
        "clusters": clusters,
    }
    return report


def _go_to_cluster(cluster_id: Optional[Union[str, int]]):
    st.session_state.page = "cluster"
    st.session_state.selected_cluster = cluster_id


def _go_home():
    st.session_state.page = "home"
    st.session_state.selected_cluster = None


def show_home(report):
    st.title(report.get("name", "Report"))
    st.write(
        f"**Period:** {report.get('start_datetime', '')} to {report.get('end_datetime', '')}"
    )
    platforms = report.get("platforms", [])
    if platforms:
        st.write(f"**Platform:** {', '.join(platforms)}")

    # Top-level metrics
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Videos", f"{report.get('overall_video_count', 0):,}")
    with col2:
        st.metric(
            "Total Impressions",
            f"{report.get('overall_impressions_count', 0):,}",
        )

    # Average impressions per cluster
    clusters = report.get("clusters", [])
    avg_imp_per_cluster = None
    try:
        if clusters:
            total_imp = sum(c.get("impressions_count", 0) for c in clusters)
            avg_imp_per_cluster = total_imp / len(clusters)
    except Exception:
        avg_imp_per_cluster = None

    if avg_imp_per_cluster is not None:
        st.metric("Avg Impressions / Cluster", f"{int(avg_imp_per_cluster):,}")

    st.header("Clusters")
    st.caption("Showing Turkish (original) with English translation")
    # Sort clusters by video_count descending
    clusters = sorted(
        report.get("clusters", []), key=lambda c: c.get("video_count", 0), reverse=True
    )
    for cluster in clusters:
        with st.container():
            colA, colB = st.columns([3, 1])
            with colA:
                headline_tr = cluster.get("cluster_headline", "Untitled Cluster")
                headline_en = translate_text(headline_tr, dest="en")
                st.subheader(headline_tr)
                if headline_en and headline_en != headline_tr:
                    st.caption(f"EN: {headline_en}")

                keywords = cluster.get("keywords")
                if keywords:
                    # keywords may be str or list
                    if isinstance(keywords, list):
                        keywords_str = ", ".join(keywords)
                        keywords_en = translate_text(keywords, dest="en")
                        st.caption(f"Keywords (TR): {keywords_str}")
                        if isinstance(keywords_en, list):
                            st.caption(f"Keywords (EN): {', '.join(keywords_en)}")
                    else:
                        keywords_en = translate_text(keywords, dest="en")
                        st.caption(f"Keywords (TR): {keywords}")
                        if isinstance(keywords_en, str) and keywords_en != keywords:
                            st.caption(f"Keywords (EN): {keywords_en}")
            with colB:
                videos = cluster.get("video_count", 0)
                imps = cluster.get("impressions_count", 0)
                st.metric("Videos", videos)
                st.metric("Impressions", f"{imps:,}")
                avg_imp = None
                try:
                    if videos:
                        avg_imp = imps / videos
                except Exception:
                    avg_imp = None
                if avg_imp is not None:
                    st.metric("Avg Impressions / Video", f"{int(avg_imp):,}")

            st.button(
                "View Details →",
                key=f"view-details-{cluster.get('cluster_id')}",
                on_click=_go_to_cluster,
                args=(cluster.get("cluster_id"),),
            )

            st.divider()


def show_cluster(report):
    st.button("← Back to Overview", key="back-to-overview", on_click=_go_home)

    # Guard against transient state: only proceed if selected_cluster is set
    selected = st.session_state.get("selected_cluster")
    clusters = report.get("clusters", [])
    cluster = None
    if selected is not None:
        cluster = next((c for c in clusters if c.get("cluster_id") == selected), None)
    if not cluster:
        # If state isn't ready, guide the user or offer to go back
        st.info("Cluster not found. Returning to overview…")
        _go_home()
        return

    headline_tr = cluster.get("cluster_headline", "Cluster")
    headline_en = translate_text(headline_tr, dest="en")
    st.title(headline_tr)
    if headline_en and headline_en != headline_tr:
        st.caption(f"EN: {headline_en}")

    keywords = cluster.get("keywords")
    if keywords:
        if isinstance(keywords, list):
            keywords_str = ", ".join(keywords)
            keywords_en = translate_text(keywords, dest="en")
            st.write(f"**Keywords (TR):** {keywords_str}")
            if isinstance(keywords_en, list):
                st.write(f"**Keywords (EN):** {', '.join(keywords_en)}")
        else:
            keywords_en = translate_text(keywords, dest="en")
            st.write(f"**Keywords (TR):** {keywords}")
            if isinstance(keywords_en, str) and keywords_en != keywords:
                st.write(f"**Keywords (EN):** {keywords_en}")

    st.subheader("Summary")
    summary = cluster.get("cluster_summary")
    if summary:
        # Show original summary with English translation when available
        st.write(summary)
        summary_en = translate_text(summary, dest="en")
        if isinstance(summary_en, str) and summary_en and summary_en != summary:
            st.caption(f"EN: {summary_en}")

    col1, col2, col3 = st.columns(3)
    videos = cluster.get("video_count", 0)
    imps = cluster.get("impressions_count", 0)
    col1.metric("Videos", videos)
    col2.metric("Impressions", f"{imps:,}")
    avg_imp = None
    try:
        if videos:
            avg_imp = imps / videos
    except Exception:
        avg_imp = None
    if avg_imp is not None:
        col3.metric("Avg Impressions / Video", f"{int(avg_imp):,}")

    st.subheader("Videos")
    # Keyword filter UI
    cluster_keywords = cluster.get("keywords") or []
    if isinstance(cluster_keywords, str):
        cluster_keywords = [cluster_keywords]
    selected_keywords = st.multiselect(
        "Filter by keyword",
        options=cluster_keywords,
        default=[],
        help="Show only videos containing any selected keyword",
    )

    contents_all = cluster.get("contents", [])
    if selected_keywords:

        def _has_kw(v):
            kws = v.get("keywords")
            if isinstance(kws, list):
                return any(k in kws for k in selected_keywords)
            if isinstance(kws, str):
                return any(k in kws for k in selected_keywords)
            return False

        contents_all = [v for v in contents_all if _has_kw(v)]

    contents = sorted(contents_all, key=lambda x: x.get("impressions", 0), reverse=True)

    # Build a table-friendly list of rows
    table_rows = []
    for i, v in enumerate(contents, 1):
        kws = v.get("keywords")
        if isinstance(kws, list):
            kws_str = ", ".join(kws)
        else:
            kws_str = kws or ""
        table_rows.append(
            {
                "#": i,
                "Title": v.get("title") or "",
                "URL": v.get("content_url") or "",
                # Format as string with thousands separator to avoid bad column formats
                "Impressions": f"{int(v.get('impressions', 0)):,}",
                "Keywords": kws_str,
            }
        )

    # Prefer st.dataframe with link column configuration when available
    try:
        st.dataframe(
            table_rows,
            column_config={
                "#": st.column_config.NumberColumn("#", width="small"),
                "Title": st.column_config.TextColumn("Title", width="medium"),
                "URL": st.column_config.LinkColumn(
                    "URL", help="Open video link", width="medium"
                ),
                "Impressions": st.column_config.TextColumn(
                    "Impressions", width="small"
                ),
                "Keywords": st.column_config.TextColumn("Keywords", width="large"),
            },
            use_container_width=True,
            hide_index=True,
        )
    except Exception:
        # Fallback: simple table with URLs as text
        st.table(table_rows)

    # Download filtered table as CSV
    import io

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["index", "title", "url", "impressions", "keywords"])
    for i, v in enumerate(contents, 1):
        kws = v.get("keywords")
        if isinstance(kws, list):
            kws_str = ", ".join(kws)
        else:
            kws_str = kws or ""
        writer.writerow(
            [
                i,
                v.get("title") or "",
                v.get("content_url") or "",
                int(v.get("impressions", 0)),
                kws_str,
            ]
        )
    csv_bytes = output.getvalue().encode("utf-8")
    st.download_button(
        label="Download filtered videos (CSV)",
        data=csv_bytes,
        file_name=f"cluster_{cluster.get('cluster_id')}_videos.csv",
        mime="text/csv",
    )


def main():
    report = load_report()

    if "page" not in st.session_state:
        st.session_state.page = "home"
    if "selected_cluster" not in st.session_state:
        st.session_state.selected_cluster = None

    if st.session_state.page == "home":
        show_home(report)
    elif st.session_state.page == "cluster":
        show_cluster(report)
    else:
        st.session_state.page = "home"
        show_home(report)


if __name__ == "__main__":
    main()
