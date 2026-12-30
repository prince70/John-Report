# -*- coding: utf-8 -*-
"""
车间报工异常统计
数据来源：fastAPI/ProcessReporting/全车间_订单工序报工.exe 生成的 xlsx（异常汇总 sheet）
"""

import os
import re
import glob
import subprocess
import threading
from datetime import datetime, date
from typing import Optional

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

router = APIRouter()

# ---- 路径 ----
# 当前文件: fastAPI/demo1/Abus_BigData_Cal/xxx.py  ->  fastAPI/ProcessReporting
BASE_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "ProcessReporting"))
EXE_PATH = os.path.join(BASE_DIR, "全车间_订单工序报工.exe")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

SHEET_NAME = "异常汇总"

# 【查看统计】弹窗的三个分页：key -> Excel sheet 名
STAT_SHEETS = {
    "timeEarly": "本工序报工时间早于前工序",
    "qtyMore": "本工序报工数量多于前工序",
    "delivered": "已落货未完成",
}

STAT_COLUMNS = ["车间", "前工序", "工序", "工单数量", "计划产量汇总"]

# 统计弹窗中可筛选 / 可排序的列
STAT_FILTER_COLUMNS = ["车间", "前工序", "工序"]
STAT_SORT_COLUMNS = STAT_COLUMNS
STAT_NUMERIC_COLUMNS = ["工单数量", "计划产量汇总"]

# 统计 sheet 的读表缓存：path -> {sheet -> df}
_stat_cache = {"path": None, "mtime": None, "size": None, "dfs": {}}

# 页面对应的 Excel【异常原因】取值
# 值为元组：exe 生成器先后用过「后工序/本工序」两种措辞，全部兼容以防措辞再变
TYPE_MAP = {
    "delivered": ("已落货未完成",),
    "timeEarly": ("本工序报工时间早于前工序", "后工序报工时间早于前工序"),
    "qtyMore": ("本工序报工数量多于前工序", "后工序报工数量多于前工序"),
}

# 表格展示的列
DISPLAY_COLUMNS = [
    "订单批号", "确定交期", "料品编码", "料品名称", "料品规格",
    "工序数", "已报工工序数", "前工序", "本工序",
    "异常原因", "差值", "异常车间", "备注",
]

# 模糊搜索的文本列
TEXT_FILTERS = ["订单批号", "料品编码", "料品名称", "料品规格", "前工序", "本工序", "异常车间"]

# 下拉选项列
OPTION_COLUMNS = ["料品名称", "料品规格", "前工序", "本工序", "异常车间"]

_lock = threading.Lock()
_cache = {"mtime": None, "size": None, "path": None, "df": None}

# 冷却期（秒）：距上次成功生成不足此值时，点击菜单不重复跑 exe
COOLDOWN_SECONDS = 600

# 报表生成任务状态（exe 单次约 95s，前端轮询进度）
_task = {"running": False, "started_at": None, "finished_at": None,
         "file": None, "error": None, "log": "", "last_success_ts": 0.0}


# ---------------- 工具函数 ----------------
def _latest_xlsx() -> Optional[str]:
    """取 output 下最新的结果 xlsx（排除 ~$ 临时锁文件）"""
    if not os.path.isdir(OUTPUT_DIR):
        return None
    files = [
        f for f in glob.glob(os.path.join(OUTPUT_DIR, "*.xlsx"))
        if not os.path.basename(f).startswith("~$")
    ]
    if not files:
        return None
    return max(files, key=os.path.getmtime)


def _run_exe_sync(timeout: int = 1800) -> str:
    """
    同步运行 exe，返回新生成的文件路径。

    注意：exe 结尾会 input() 等回车。若直接给 stdout=PIPE 喂 b"\\n"，
    子进程可能在写进度时触发管道阻塞/提前退出，导致 exe 实际没跑完。
    因此这里重定向到临时文件，避免管道交互问题。
    """
    if not os.path.exists(EXE_PATH):
        raise HTTPException(status_code=500, detail=f"未找到报表程序：{EXE_PATH}")
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    before = _latest_xlsx()
    log_path = os.path.join(OUTPUT_DIR, "_run_log.txt")

    with open(log_path, "wb") as lf:
        try:
            proc = subprocess.run(
                [EXE_PATH],
                cwd=BASE_DIR,
                input=b"\n",              # exe 结束时按回车退出（DEVNULL 会让它立刻失败）
                stdout=lf,
                stderr=subprocess.STDOUT,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            raise HTTPException(status_code=500, detail="报表程序运行超时（超过 30 分钟）")

    try:
        with open(log_path, "rb") as lf:
            _task["log"] = lf.read()[-2000:].decode("gbk", errors="ignore")
    except OSError:
        pass

    after = _latest_xlsx()
    if after and after != before:
        return after

    # 没有新文件：说明 exe 失败或没产出
    raise HTTPException(
        status_code=500,
        detail=f"报表程序未生成新文件（退出码 {proc.returncode}）：{_task['log'][-600:]}"
    )


def _task_worker():
    """后台线程执行 exe"""
    try:
        path = _run_exe_sync()
        _task["file"] = path
        _task["last_success_ts"] = datetime.now().timestamp()
    except Exception as e:
        _task["error"] = str(getattr(e, "detail", e))
    finally:
        _task["running"] = False
        _task["finished_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _load_df(path: str) -> pd.DataFrame:
    """按文件 mtime 缓存，避免重复读取大表"""
    st = os.stat(path)
    with _lock:
        if (_cache["df"] is not None and _cache["path"] == path
                and _cache["mtime"] == st.st_mtime and _cache["size"] == st.st_size):
            return _cache["df"]

        df = pd.read_excel(path, sheet_name=SHEET_NAME)
        df.columns = [str(c).strip() for c in df.columns]
        for col in DISPLAY_COLUMNS:
            if col not in df.columns:
                df[col] = None
        _cache["path"] = path
        _cache["mtime"] = st.st_mtime
        _cache["size"] = st.st_size
        _cache["df"] = df
        return df


def _is_blank(v) -> bool:
    if v is None:
        return True
    try:
        if pd.isna(v):
            return True
    except (TypeError, ValueError):
        pass
    return str(v).strip() in ("", "nan", "NaT", "None")


def _fmt_date(v) -> Optional[str]:
    if _is_blank(v):
        return None
    if isinstance(v, (pd.Timestamp, datetime)):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, date):
        return v.strftime("%Y-%m-%d")
    return str(v).strip()


def _fmt_num(v) -> Optional[str]:
    """工序数等数值列；空值统一返回 '-'，避免前端显示空白"""
    if _is_blank(v):
        return "-"
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v).strip()
    return str(int(f)) if f == int(f) else str(f)


def _fmt_text(v) -> str:
    """文本列；空值统一返回 '-'"""
    if _is_blank(v):
        return "-"
    return str(v).strip()


def _clean(row: dict) -> dict:
    out = {}
    for col in DISPLAY_COLUMNS:
        v = row.get(col)
        if col == "确定交期":
            out[col] = _fmt_date(v)
        elif col in ("工序数", "已报工工序数", "差值"):
            out[col] = _fmt_num(v)
        else:
            out[col] = _fmt_text(v)
    return out


def _clean_stat(row: dict) -> dict:
    """统计弹窗 5 列的清洗；注意不能复用 _clean（它只认 DISPLAY_COLUMNS）"""
    out = {}
    for col in STAT_COLUMNS:
        v = row.get(col)
        out[col] = _fmt_num(v) if col in STAT_NUMERIC_COLUMNS else _fmt_text(v)
    return out


def _load_stat_sheet(path: str, sheet_name: str) -> Optional[pd.DataFrame]:
    """读统计 sheet（按文件 mtime 缓存全部已读 sheet，避免每次重复解析大表）"""
    st = os.stat(path)
    with _lock:
        if _stat_cache["path"] != path or _stat_cache["mtime"] != st.st_mtime or _stat_cache["size"] != st.st_size:
            _stat_cache.update({"path": path, "mtime": st.st_mtime, "size": st.st_size, "dfs": {}})

        if sheet_name in _stat_cache["dfs"]:
            return _stat_cache["dfs"][sheet_name]

    df = pd.read_excel(path, sheet_name=sheet_name)
    df.columns = [str(c).strip() for c in df.columns]
    for col in STAT_COLUMNS:
        if col not in df.columns:
            df[col] = None
    df = df[STAT_COLUMNS]

    with _lock:
        _stat_cache["dfs"][sheet_name] = df
    return df


def _apply_stat_filters(df: pd.DataFrame, params: dict) -> pd.DataFrame:
    """统计弹窗的三列模糊筛选"""
    out = df
    for col in STAT_FILTER_COLUMNS:
        val = (params.get(col) or "").strip()
        if val:
            out = out[out[col].astype(str).str.contains(re.escape(val), case=False, na=False)]
    return out


def _apply_stat_sort(df: pd.DataFrame, sort_col: Optional[str], sort_dir: Optional[str]) -> pd.DataFrame:
    """统计弹窗排序：数值列按数值，其余按字符串，空值排最后"""
    if not sort_col or sort_col not in STAT_SORT_COLUMNS:
        return df
    if sort_dir not in ("ascending", "descending"):
        return df

    if sort_col in STAT_NUMERIC_COLUMNS:
        num = df[sort_col].astype(str).str.replace(r"[^0-9.\-]", "", regex=True)
        key = pd.to_numeric(num, errors="coerce")
    else:
        key = df[sort_col].astype(str)

    return df.assign(_sort_key=key).sort_values(
        by="_sort_key",
        ascending=(sort_dir == "ascending"),
        na_position="last",
        kind="stable",
    ).drop(columns=["_sort_key"])


def _apply_filters(df: pd.DataFrame, exception_type: str, params: dict) -> pd.DataFrame:
    targets = TYPE_MAP.get(exception_type)
    if not targets:
        raise HTTPException(status_code=400, detail=f"未知的异常类型：{exception_type}")

    reason = df["异常原因"].astype(str).str.strip()
    out = df[reason.isin(targets)]

    for col in TEXT_FILTERS:
        val = (params.get(col) or "").strip()
        if val:
            out = out[out[col].astype(str).str.contains(re.escape(val), case=False, na=False)]

    d1 = (params.get("交期开始") or "").strip()
    d2 = (params.get("交期结束") or "").strip()
    if d1 or d2:
        d = pd.to_datetime(out["确定交期"], errors="coerce")
        if d1:
            out = out[d >= pd.Timestamp(d1)]
        if d2:
            out = out[d <= pd.Timestamp(d2)]
    return out


# ---------------- 接口 ----------------
@router.get("/processReportException/status")
def get_status():
    """exe 是否就绪 + 当前最新报表文件"""
    path = _latest_xlsx()
    return {
        "status": "success",
        "data": {
            "exe_ready": os.path.exists(EXE_PATH),
            "exe_path": EXE_PATH,
            "output_dir": OUTPUT_DIR,
            "latest_file": os.path.basename(path) if path else None,
            "latest_file_time": datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m-%d %H:%M:%S") if path else None,
            "available_types": list(TYPE_MAP.keys()),
        },
    }


@router.post("/processReportException/run")
def run_report(force: bool = Query(False)):
    """启动报表生成任务（后台线程，exe 约需 95s）

    冷却期内（默认 10 分钟）不重复生成，直接复用已有数据；
    force=true 可强制重新生成。
    """
    if _task["running"]:
        return {
            "status": "running",
            "message": "报表正在生成中，请稍候",
            "data": {"started_at": _task["started_at"]},
        }

    # 冷却期检查
    if not force:
        elapsed = datetime.now().timestamp() - _task["last_success_ts"]
        if _task["last_success_ts"] and elapsed < COOLDOWN_SECONDS:
            remain = int(COOLDOWN_SECONDS - elapsed)
            return {
                "status": "cooldown",
                "message": f"数据已是最新，{remain} 秒后可强制刷新",
                "data": {
                    "remain_seconds": remain,
                    "file": os.path.basename(_latest_xlsx() or ""),
                },
            }

    _task.update({
        "running": True, "error": None, "file": None, "log": "",
        "started_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "finished_at": None,
    })
    with _lock:
        _cache["df"] = None

    t = threading.Thread(target=_task_worker, daemon=True)
    t.start()
    return {
        "status": "started",
        "message": "报表生成中，约需 1-2 分钟",
        "data": {"started_at": _task["started_at"]},
    }


@router.get("/processReportException/run-status")
def run_status():
    """前端轮询：报表生成进度"""
    return {
        "status": "success",
        "data": {
            "running": _task["running"],
            "error": _task["error"],
            "file": os.path.basename(_task["file"]) if _task["file"] else None,
            "started_at": _task["started_at"],
            "finished_at": _task["finished_at"],
            "cooldown_remain": max(
                0,
                int(COOLDOWN_SECONDS - (datetime.now().timestamp() - _task["last_success_ts"]))
            ) if _task["last_success_ts"] else 0,
        },
    }


@router.get("/processReportException/options")
def get_options(exception_type: str = Query("delivered", alias="异常类型")):
    """筛选卡片下拉选项（基于当前异常类别的数据）"""
    path = _latest_xlsx()
    if not path:
        return {"status": "success", "data": {c: [] for c in OPTION_COLUMNS}, "file": None}

    df = _apply_filters(_load_df(path), exception_type, {})
    data = {}
    for col in OPTION_COLUMNS:
        vals = sorted({str(v).strip() for v in df[col].dropna().unique() if str(v).strip()})
        data[col] = vals
    return {
        "status": "success",
        "data": data,
        "file": os.path.basename(path),
    }


@router.get("/processReportException/stats")
def stats(
    异常类型: str = Query(..., alias="异常类型"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    排序列: Optional[str] = Query(None),
    排序方向: Optional[str] = Query(None),
    车间: Optional[str] = Query(None),
    前工序: Optional[str] = Query(None),
    工序: Optional[str] = Query(None),
):
    """【查看统计】弹窗：读 output 最新 Excel 的对应 sheet，只返回指定 5 列

    支持车间/前工序/工序三列模糊筛选，以及全部 5 列的升序/降序排序。
    """
    sheet_name = STAT_SHEETS.get(异常类型)
    if not sheet_name:
        raise HTTPException(status_code=400, detail=f"未知的统计类型：{异常类型}")

    path = _latest_xlsx()
    if not path:
        return {
            "status": "empty",
            "message": "尚未生成报表，请点击“重新生成数据”",
            "data": {"rows": [], "total": 0},
            "file": None,
        }

    try:
        df = _load_stat_sheet(path, sheet_name)
    except ValueError:
        return {
            "status": "empty",
            "message": f"当前报表缺少「{sheet_name}」工作表",
            "data": {"rows": [], "total": 0},
            "file": os.path.basename(path),
        }

    filtered = _apply_stat_filters(df, {"车间": 车间, "前工序": 前工序, "工序": 工序})
    filtered = _apply_stat_sort(filtered, 排序列, 排序方向)

    total = len(filtered)
    start = (page - 1) * page_size
    rows = [_clean_stat(r) for r in filtered.iloc[start:start + page_size].to_dict("records")]

    return {
        "status": "success",
        "data": {"rows": rows, "total": total, "page": page, "page_size": page_size},
        "file": os.path.basename(path),
        "generated_at": datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m-%d %H:%M:%S"),
    }


@router.get("/processReportException/stats-options")
def stats_options(异常类型: str = Query(..., alias="异常类型")):
    """统计弹窗的下拉选项：车间 / 前工序 / 工序 的去重值"""
    sheet_name = STAT_SHEETS.get(异常类型)
    if not sheet_name:
        raise HTTPException(status_code=400, detail=f"未知的统计类型：{异常类型}")

    path = _latest_xlsx()
    if not path:
        return {"status": "success", "data": {c: [] for c in STAT_FILTER_COLUMNS}, "file": None}

    try:
        df = _load_stat_sheet(path, sheet_name)
    except ValueError:
        return {"status": "success", "data": {c: [] for c in STAT_FILTER_COLUMNS}, "file": os.path.basename(path)}

    data = {}
    for col in STAT_FILTER_COLUMNS:
        vals = sorted({str(v).strip() for v in df[col].dropna().unique() if str(v).strip() and str(v).strip() != "-"})
        data[col] = vals
    return {
        "status": "success",
        "data": data,
        "file": os.path.basename(path),
    }


@router.get("/processReportException/export")
def export(
    exception_type: str = Query(..., alias="异常类型"),
    订单批号: Optional[str] = Query(None),
    料品编码: Optional[str] = Query(None),
    料品名称: Optional[str] = Query(None),
    料品规格: Optional[str] = Query(None),
    前工序: Optional[str] = Query(None),
    本工序: Optional[str] = Query(None),
    异常车间: Optional[str] = Query(None),
    交期开始: Optional[str] = Query(None),
    交期结束: Optional[str] = Query(None),
):
    """导出全部筛选结果，不分页（区别于 query 接口的 500 条上限）"""
    path = _latest_xlsx()
    if not path:
        return {
            "status": "empty",
            "message": "尚未生成报表，请点击“重新生成数据”",
            "data": {"rows": [], "total": 0},
            "file": None,
        }

    params = {
        "订单批号": 订单批号, "料品编码": 料品编码, "料品名称": 料品名称,
        "料品规格": 料品规格, "前工序": 前工序, "本工序": 本工序,
        "异常车间": 异常车间, "交期开始": 交期开始, "交期结束": 交期结束,
    }
    filtered = _apply_filters(_load_df(path), exception_type, params)
    rows = [_clean(r) for r in filtered.to_dict("records")]

    return {
        "status": "success",
        "data": {"rows": rows, "total": len(rows)},
        "file": os.path.basename(path),
        "generated_at": datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m-%d %H:%M:%S"),
    }


@router.get("/processReportException/query")
def query(
    exception_type: str = Query(..., alias="异常类型"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    排序列: Optional[str] = Query(None),
    排序方向: Optional[str] = Query(None),
    订单批号: Optional[str] = Query(None),
    料品编码: Optional[str] = Query(None),
    料品名称: Optional[str] = Query(None),
    料品规格: Optional[str] = Query(None),
    前工序: Optional[str] = Query(None),
    本工序: Optional[str] = Query(None),
    异常车间: Optional[str] = Query(None),
    交期开始: Optional[str] = Query(None),
    交期结束: Optional[str] = Query(None),
):
    path = _latest_xlsx()
    if not path:
        return {
            "status": "empty",
            "message": "尚未生成报表，请点击“重新生成报表”",
            "data": {"rows": [], "total": 0},
            "file": None,
        }

    params = {
        "订单批号": 订单批号, "料品编码": 料品编码, "料品名称": 料品名称,
        "料品规格": 料品规格, "前工序": 前工序, "本工序": 本工序,
        "异常车间": 异常车间, "交期开始": 交期开始, "交期结束": 交期结束,
    }
    filtered = _apply_filters(_load_df(path), exception_type, params)

    # 排序：作用于全部筛选结果后再分页（与 Excel 对整列排序一致）
    if 排序列 and 排序列 in DISPLAY_COLUMNS and 排序方向 in ("ascending", "descending"):
        sort_col = 排序列
        # 数值列转数值排序，其余按字符串；空值统一排最后
        if sort_col in ("工序数", "已报工工序数", "差值"):
            # 差值等列可能带单位后缀（如 "584869 s"），先剥离非数字字符再转数值
            num = filtered[sort_col].astype(str).str.replace(r"[^0-9.\-]", "", regex=True)
            filtered = filtered.assign(_sort_key=pd.to_numeric(num, errors="coerce"))
            sort_col = "_sort_key"
        else:
            filtered = filtered.assign(_sort_key=filtered[排序列].astype(str))
            sort_col = "_sort_key"
        filtered = filtered.sort_values(
            by=sort_col,
            ascending=(排序方向 == "ascending"),
            na_position="last",
            kind="stable",
        ).drop(columns=["_sort_key"])

    total = len(filtered)
    start = (page - 1) * page_size
    rows = [_clean(r) for r in filtered.iloc[start:start + page_size].to_dict("records")]

    return {
        "status": "success",
        "data": {"rows": rows, "total": total, "page": page, "page_size": page_size},
        "file": os.path.basename(path),
        "generated_at": datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m-%d %H:%M:%S"),
    }