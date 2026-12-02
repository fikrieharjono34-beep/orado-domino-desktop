import asyncio
import datetime
import inspect
import json
import urllib.parse
import flet as ft


# =============================================================================
# HELPER KOMPATIBILITAS LINTAS VERSI FLET (0.24 HINGGA 0.80+ / 1.0)
# =============================================================================
def pad(left: float = 0, top: float = 0, right: float = 0, bottom: float = 0):
    if hasattr(ft, "Padding"):
        return ft.Padding(left=left, top=top, right=right, bottom=bottom)
    return ft.padding.only(left=left, top=top, right=right, bottom=bottom)


def border_all(w: float, color: str):
    if hasattr(ft, "Border") and hasattr(ft.Border, "all"):
        return ft.Border.all(w, color)
    return ft.border.all(w, color)


def make_pill(
    label: str,
    on_click,
    bgcolor: str = "#1E293B",
    color: str = "#E2E8F0",
    height: float = 34,
    width: float | None = None,
    expand: bool | int = False,
    border_color: str | None = None,
    font_size: float = 12,
    radius: float = 8,
    px: float = 10,
    tooltip: str | None = None,
):
    txt = ft.Text(
        label,
        color=color,
        size=font_size,
        weight=ft.FontWeight.BOLD,
        text_align=ft.TextAlign.CENTER,
        max_lines=1,
        overflow=ft.TextOverflow.ELLIPSIS,
    )
    box = ft.Container(
        content=txt,
        bgcolor=bgcolor,
        height=height,
        width=width,
        expand=expand,
        border_radius=radius,
        padding=pad(px, 2, px, 2),
        alignment=ft.Alignment(0, 0),
        border=border_all(1, border_color) if border_color else None,
        on_click=on_click,
        tooltip=tooltip,
        ink=True,
    )
    return box, txt


async def _await_coro(coro):
    try:
        await coro
    except Exception:
        pass


# =============================================================================
# APLIKASI UTAMA ORADO DOMINO 101
# =============================================================================
def main(page: ft.Page):
    page.title = "ORADO Domino 101"
    page.padding = 6
    page.spacing = 6
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#060A12"

    platform_str = str(getattr(page, "platform", "")).lower()
    is_web_platform = bool(getattr(page, "web", False)) or ("web" in platform_str)

    # =========================================================================
    # STATE PERTANDINGAN ORADO DOMINO 101
    # =========================================================================
    state = {
        "event_name": "KEJUARAAN DOMINO ORADO",
        "table_no": "MEJA 01",
        "stage_name": "PENYISIHAN",
        "match_mode": "2V2",  # 2V2 atau 1V1
        "format": "BO3",      # BO3 atau BO5
        "set_no": 1,
        "round_no": 1,
        "balak_num": 0,       # 0..6 -> BALAK 0-0 s/d 6-6
        "active_team": "A",   # Tim target input skor ("A" = Merah, "B" = Biru)
        "turn_team": "A",     # Tim pemegang giliran jalan ("🀄 JALAN")
        "team_a": "TIM MERAH",
        "player_a1": "Pemain A1",
        "player_a2": "Rekan A2",
        "team_b": "TIM BIRU",
        "player_b1": "Lawan Kiri",
        "player_b2": "Lawan Kanan",
        "score_a": 0,
        "score_b": 0,
        "sets_a": 0,
        "sets_b": 0,
        "x2_mode": False,
        "balak50_mode": False,
        "screen_locked": False,
        "sound_on": True,
        "daylight": False,
        "fullscreen": False,
        "timer_preset": 30,
        "timer_sec": 30,
        "timer_running": False,
        "warned_10s": False,
        "match_over": False,
        "status_label": "PERTANDINGAN BERJALAN",
        "ref_name": "WASIT UTAMA",
        "ref_dec": "BELUM SAH",
        "red_name": "KAPTEN MERAH",
        "red_dec": "BELUM SAH",
        "blue_name": "KAPTEN BIRU",
        "blue_dec": "BELUM SAH",
        "history": [],
        "logs": [],
        "set_summary": [],
        "archive": [],
    }

    bridge_seq = {"n": 0}

    def schedule_awaitable(res):
        if not inspect.isawaitable(res):
            return
        try:
            if hasattr(page, "run_task"):
                page.run_task(_await_coro, res)
            else:
                asyncio.create_task(_await_coro(res))
        except Exception:
            pass

    def now_str():
        return datetime.datetime.now().strftime("%H:%M:%S")

    def full_timestamp():
        return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def add_log(text: str):
        state["logs"].insert(0, f"[{now_str()}] R{state['round_no']} • {text}")
        if len(state["logs"]) > 80:
            state["logs"].pop()

    # =========================================================================
    # JEMBATAN KE WEB ENGINE (SUARA WASIT, PETIR & PARTIKEL 60FPS, PDF A4)
    # =========================================================================
    def send_bridge(cmd: str, data: dict | None = None):
        bridge_seq["n"] += 1
        payload_obj = {"cmd": cmd, "data": data or {}, "seq": bridge_seq["n"]}
        payload_json = json.dumps(payload_obj, separators=(",", ":"))
        payload_lit = json.dumps(payload_json)

        js_snippet = (
            f"try {{"
            f"  var msg = JSON.parse({payload_lit});"
            f"  if (window.oradoBridge) window.oradoBridge(msg);"
            f"  else {{ window.__oradoPendingQueue = window.__oradoPendingQueue || []; window.__oradoPendingQueue.push(msg); }}"
            f"  if (typeof BroadcastChannel !== 'undefined') {{"
            f"    var bc = new BroadcastChannel('orado_bridge_channel');"
            f"    bc.postMessage(msg);"
            f"    bc.close();"
            f"  }}"
            f"}} catch (e) {{}}"
        )

        try:
            import js as _pyodide_js

            _pyodide_js.eval(js_snippet)
        except Exception:
            pass

        fn = getattr(page, "run_javascript", None)
        if callable(fn):
            try:
                schedule_awaitable(fn(js_snippet))
            except Exception:
                pass

        if cmd in (
            "sfx",
            "voice",
            "thor_lightning",
            "visual_fx",
            "fullscreen",
            "export_pdf_a4",
            "export_txt",
            "theme",
            "wakelock",
        ):
            encoded = urllib.parse.quote(payload_json, safe="")
            hash_str = f"#orado_cmd={encoded}"
            if is_web_platform and hasattr(page, "launch_url"):
                try:
                    schedule_awaitable(page.launch_url(hash_str))
                except Exception:
                    pass

    def trigger_sfx(key: str):
        if state["sound_on"]:
            send_bridge("sfx", {"key": key})

    def trigger_voice(key: str):
        if state["sound_on"]:
            send_bridge("voice", {"key": key})

    def trigger_fx(fx: str, side: str = "center"):
        send_bridge("visual_fx", {"fx": fx, "side": side})

    def trigger_lightning(side: str = "center"):
        send_bridge("thor_lightning", {"side": side})

    # =========================================================================
    # DIALOG & NOTIFIKASI
    # =========================================================================
    def open_dlg(dlg):
        if hasattr(page, "show_dialog"):
            page.show_dialog(dlg)
        elif hasattr(page, "open"):
            page.open(dlg)
        else:
            if dlg not in page.overlay:
                page.overlay.append(dlg)
            dlg.open = True
            page.update()

    def close_dlg(dlg):
        if hasattr(page, "pop_dialog"):
            try:
                page.pop_dialog()
                return
            except Exception:
                pass
        if hasattr(page, "close"):
            try:
                page.close(dlg)
                return
            except Exception:
                pass
        dlg.open = False
        page.update()

    def show_snack(msg: str):
        sb = ft.SnackBar(content=ft.Text(msg, weight=ft.FontWeight.BOLD), duration=2000)
        if hasattr(page, "show_dialog"):
            page.show_dialog(sb)
        elif hasattr(page, "open"):
            page.open(sb)
        else:
            page.snack_bar = sb
            sb.open = True
            page.update()

    def check_lock() -> bool:
        if state["screen_locked"]:
            show_snack("🔒 Layar terkunci! Ketuk ikon gembok di kanan atas untuk membuka.")
            return True
        return False

    # =========================================================================
    # ARSIP & LAPORAN PDF A4 RESMI
    # =========================================================================
    def build_report_payload() -> dict:
        return {
            "timestamp": full_timestamp(),
            "event_name": state["event_name"],
            "table_no": state["table_no"],
            "stage_name": state["stage_name"],
            "match_mode": state["match_mode"],
            "format": state["format"],
            "team_a": state["team_a"],
            "player_a1": state["player_a1"],
            "player_a2": state["player_a2"],
            "team_b": state["team_b"],
            "player_b1": state["player_b1"],
            "player_b2": state["player_b2"],
            "sets_a": state["sets_a"],
            "sets_b": state["sets_b"],
            "score_a": state["score_a"],
            "score_b": state["score_b"],
            "status_label": state["status_label"],
            "ref_name": state["ref_name"],
            "ref_dec": state["ref_dec"],
            "red_name": state["red_name"],
            "red_dec": state["red_dec"],
            "blue_name": state["blue_name"],
            "blue_dec": state["blue_dec"],
            "set_summary": list(state["set_summary"]),
            "logs": list(state["logs"][:45]),
        }

    def archive_current_match(silent: bool = False):
        rec = build_report_payload()
        state["archive"].insert(0, rec)
        if len(state["archive"]) > 30:
            state["archive"].pop()
        send_bridge("save_archive", {"archive": state["archive"]})
        if not silent:
            show_snack("Pertandingan tersimpan ke Arsip.")

    # =========================================================================
    # LOGIKA PERTANDINGAN ORADO DOMINO 101
    # =========================================================================
    def save_snapshot():
        state["history"].append(
            {
                "score_a": state["score_a"],
                "score_b": state["score_b"],
                "sets_a": state["sets_a"],
                "sets_b": state["sets_b"],
                "set_no": state["set_no"],
                "round_no": state["round_no"],
                "turn_team": state["turn_team"],
                "x2_mode": state["x2_mode"],
                "balak50_mode": state["balak50_mode"],
                "match_over": state["match_over"],
                "status_label": state["status_label"],
                "set_summary": list(state["set_summary"]),
            }
        )
        if len(state["history"]) > 50:
            state["history"].pop(0)

    def target_sets() -> int:
        return 3 if state["format"] == "BO5" else 2

    def finish_set(winner: str, reason: str, force_match_win: bool = False):
        win_team = state["team_a"] if winner == "A" else state["team_b"]
        side = "left" if winner == "A" else "right"
        if winner == "A":
            state["sets_a"] += 1
        else:
            state["sets_b"] += 1

        state["set_summary"].append(
            f"Set {state['set_no']}: {state['team_a']} ({state['score_a']}) vs {state['team_b']} ({state['score_b']}) — {win_team} [{reason}]"
        )
        add_log(f"SET {state['set_no']} DIMENANGKAN {win_team} ({reason})")

        if force_match_win or state["sets_a"] >= target_sets() or state["sets_b"] >= target_sets():
            state["match_over"] = True
            state["timer_running"] = False
            state["status_label"] = f"JUARA: {win_team} ({reason})"
            trigger_sfx("sfx_big_score")
            trigger_voice("menang_laga")
            trigger_fx("confetti_grand", side)
            trigger_lightning(side)
            archive_current_match(silent=True)
        else:
            state["status_label"] = f"SET {state['set_no']} MILIK {win_team} • LANJUT SET {state['set_no'] + 1}"
            state["set_no"] += 1
            state["round_no"] = 1
            state["turn_team"] = winner
            state["score_a"] = 0
            state["score_b"] = 0
            state["x2_mode"] = False
            state["balak50_mode"] = False
            trigger_sfx("sfx_score_pop")
            trigger_voice("menang_set")
            trigger_fx("confetti_set", side)

    def apply_points(
        team: str,
        base_pts: int,
        label: str = "POIN",
        ignore_modifiers: bool = False,
        instant_win_set: bool = False,
        advance_round: bool = True,
    ):
        if check_lock():
            return
        if state["match_over"]:
            show_snack("Laga selesai. Ketuk ▼ -> Reset Laga untuk mulai baru.")
            return

        save_snapshot()
        side = "left" if team == "A" else "right"
        team_name = state["team_a"] if team == "A" else state["team_b"]
        pts = int(base_pts)
        notes = []

        if not ignore_modifiers:
            if state["x2_mode"]:
                pts *= 2
                notes.append("2x Ujung")
                state["x2_mode"] = False
            if state["balak50_mode"]:
                pts += 50
                notes.append("+50 Balak")
                state["balak50_mode"] = False

        suffix = f" [{' & '.join(notes)}]" if notes else ""
        if team == "A":
            state["score_a"] += pts
            new_score = state["score_a"]
        else:
            state["score_b"] += pts
            new_score = state["score_b"]

        add_log(f"{team_name} +{pts} ({label}{suffix}) -> {new_score}")
        if advance_round:
            state["round_no"] += 1
            state["turn_team"] = team

        if instant_win_set or new_score >= 101:
            finish_set(team, f"{label} ({new_score} poin)")
        else:
            if pts >= 25:
                trigger_sfx("sfx_big_score")
                trigger_voice("skor_besar")
                trigger_fx("gold_nova", side)
                trigger_lightning(side)
            else:
                trigger_sfx("sfx_score_pop")

            if new_score >= 85:
                trigger_voice("kritis")
                trigger_fx("critical_embers", side)

        refresh_ui()

    # =========================================================================
    # 1. POPUP "⚔ Hitung Batu Beradu (Kiri & Kanan)"
    # =========================================================================
    def open_beradu_dialog(e=None):
        if check_lock():
            return
        if state["match_over"]:
            show_snack("Pertandingan sudah selesai.")
            return

        trigger_sfx("sfx_beradu")
        trigger_voice("beradu")
        trigger_lightning("center")
        trigger_fx("beradu_clash", "center")

        caller_state = {"val": state["active_team"]}

        btn_pemanggil_a, lbl_pemanggil_a = make_pill(
            f"Pemanggil: {state['team_a']}", None, bgcolor="#EF4444", color="#FFFFFF", expand=True, height=38, radius=10
        )
        btn_pemanggil_b, lbl_pemanggil_b = make_pill(
            f"Pemanggil: {state['team_b']}", None, bgcolor="#1E293B", color="#94A3B8", expand=True, height=38, radius=10
        )

        hdr_pemanggil = ft.Text(size=12, weight=ft.FontWeight.BOLD, color="#F87171")
        hdr_lawan = ft.Text(size=12, weight=ft.FontWeight.BOLD, color="#60A5FA")
        summary_line1 = ft.Text(size=12.5, weight=ft.FontWeight.BOLD, color="#38BDF8")
        summary_line2 = ft.Text(size=11.5, color="#CBD5E1")

        is_2v2 = state["match_mode"] == "2V2"

        tf_p1 = ft.TextField(label="Pemanggil Adu", value="0", expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        tf_p2 = ft.TextField(label="Rekan Setim", value="0", expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER, visible=is_2v2)
        tf_l1 = ft.TextField(label="Lawan Kiri" if is_2v2 else "Lawan", value="0", expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        tf_l2 = ft.TextField(label="Lawan Kanan", value="0", expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER, visible=is_2v2)

        def parse_int(tf: ft.TextField) -> int:
            try:
                return max(0, int((tf.value or "0").strip()))
            except ValueError:
                return 0

        def refresh_beradu_preview(ev=None):
            c = caller_state["val"]
            if c == "A":
                btn_pemanggil_a.bgcolor = "#EF4444"
                lbl_pemanggil_a.color = "#FFFFFF"
                btn_pemanggil_b.bgcolor = "#1E293B"
                lbl_pemanggil_b.color = "#94A3B8"
                hdr_pemanggil.value = f"Tim Pemanggil ({state['team_a']}):"
                hdr_pemanggil.color = "#F87171"
                hdr_lawan.value = f"Tim Lawan Kiri & Kanan ({state['team_b']}):"
                hdr_lawan.color = "#60A5FA"
            else:
                btn_pemanggil_a.bgcolor = "#1E293B"
                lbl_pemanggil_a.color = "#94A3B8"
                btn_pemanggil_b.bgcolor = "#3B82F6"
                lbl_pemanggil_b.color = "#FFFFFF"
                hdr_pemanggil.value = f"Tim Pemanggil ({state['team_b']}):"
                hdr_pemanggil.color = "#60A5FA"
                hdr_lawan.value = f"Tim Lawan Kiri & Kanan ({state['team_a']}):"
                hdr_lawan.color = "#F87171"

            p1 = parse_int(tf_p1)
            p2 = parse_int(tf_p2) if is_2v2 else 0
            l1 = parse_int(tf_l1)
            l2 = parse_int(tf_l2) if is_2v2 else 0
            tot = p1 + p2 + l1 + l2
            sum_p = p1 + p2

            if is_2v2:
                summary_line1.value = f"Total 4 Batu: {p1} + {p2} + {l1} + {l2} = {tot} mata"
                summary_line2.value = f"Adu: {sum_p} vs Kiri ({l1}) & Kanan ({l2})"
            else:
                summary_line1.value = f"Total Batu: {p1} + {l1} = {tot} mata"
                summary_line2.value = f"Adu: Pemanggil ({p1}) vs Lawan ({l1})"
            page.update()

        for tf_item in (tf_p1, tf_p2, tf_l1, tf_l2):
            tf_item.on_change = refresh_beradu_preview

        btn_pemanggil_a.on_click = lambda _: (caller_state.update({"val": "A"}), refresh_beradu_preview())
        btn_pemanggil_b.on_click = lambda _: (caller_state.update({"val": "B"}), refresh_beradu_preview())

        def proses_adu(_):
            p1 = parse_int(tf_p1)
            p2 = parse_int(tf_p2) if is_2v2 else 0
            l1 = parse_int(tf_l1)
            l2 = parse_int(tf_l2) if is_2v2 else 0

            sum_p = p1 + p2
            sum_l = l1 + l2
            tot = sum_p + sum_l
            caller = caller_state["val"]
            other = "B" if caller == "A" else "A"
            close_dlg(dlg)

            if sum_p == sum_l:
                trigger_voice("beradu_seri")
                apply_points(other, tot, f"BERADU SERI ({sum_p}={sum_l})", ignore_modifiers=True)
            elif sum_p < sum_l:
                trigger_voice("beradu_menang")
                apply_points(caller, tot, f"MENANG ADU ({sum_p} vs {sum_l})", ignore_modifiers=True)
            else:
                trigger_voice("beradu_kalah")
                apply_points(other, tot * 2, f"KALAH ADU 2X ({sum_p} vs {sum_l})", ignore_modifiers=True)

        box_pemanggil = ft.Container(
            padding=10,
            border_radius=12,
            bgcolor="#1A1520",
            border=border_all(1, "#7F1D1D"),
            content=ft.Column([hdr_pemanggil, ft.Row([tf_p1, tf_p2], spacing=8)], spacing=6, tight=True),
        )
        box_lawan = ft.Container(
            padding=10,
            border_radius=12,
            bgcolor="#121A2B",
            border=border_all(1, "#1E3A8A"),
            content=ft.Column([hdr_lawan, ft.Row([tf_l1, tf_l2], spacing=8)], spacing=6, tight=True),
        )
        box_summary = ft.Container(
            padding=10,
            border_radius=12,
            bgcolor="#0F1E2E",
            border=border_all(1, "#0284C7"),
            content=ft.Column([summary_line1, summary_line2], spacing=3, tight=True),
        )

        refresh_beradu_preview()

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text("⚔ Hitung Batu Beradu (Kiri & Kanan)", size=17, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                [ft.Row([btn_pemanggil_a, btn_pemanggil_b], spacing=8), box_pemanggil, box_lawan, box_summary],
                tight=True,
                spacing=9,
                width=390,
                scroll=ft.ScrollMode.AUTO,
            ),
            actions=[
                make_pill("Batal", lambda _: close_dlg(dlg), bgcolor="transparent", color="#94A3B8", width=80, height=38)[0],
                make_pill("Hitung & Tambah Poin", proses_adu, bgcolor="#10B981", color="#06281E", width=175, height=38, radius=18)[0],
            ],
        )
        open_dlg(dlg)

    # =========================================================================
    # 2. POPUP MANUAL / 1-13 & KALKULATOR BATU DOMINO
    # =========================================================================
    def open_manual_1_13_dialog(e=None):
        if check_lock():
            return
        trigger_sfx("click")
        target_name = state["team_a"] if state["active_team"] == "A" else state["team_b"]
        target_color = "#EF4444" if state["active_team"] == "A" else "#3B82F6"
        custom_tf = ft.TextField(label="Atau ketik angka poin bebas", keyboard_type=ft.KeyboardType.NUMBER, dense=True)

        def add_val(v: int):
            close_dlg(dlg)
            apply_points(state["active_team"], v, f"MANUAL +{v}")

        def submit_custom(_):
            try:
                v = int((custom_tf.value or "0").strip())
            except ValueError:
                show_snack("Masukkan angka bulat.")
                return
            if v <= 0:
                show_snack("Angka harus lebih dari 0.")
                return
            add_val(v)

        rows = []
        nums = list(range(1, 14))
        for start in range(0, len(nums), 5):
            chunk = nums[start : start + 5]
            rows.append(
                ft.Row(
                    [
                        make_pill(f"+{n}", lambda _, val=n: add_val(val), bgcolor=target_color, color="#FFFFFF", expand=True, height=38)[0]
                        for n in chunk
                    ],
                    spacing=6,
                )
            )

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text(f"Input Manual 1–13 → {target_name}", size=16, weight=ft.FontWeight.BOLD),
            content=ft.Column(rows + [custom_tf], tight=True, spacing=8, width=350),
            actions=[
                make_pill("Batal", lambda _: close_dlg(dlg), bgcolor="transparent", color="#94A3B8", width=80, height=36)[0],
                make_pill("Tambah Poin", submit_custom, bgcolor="#10B981", color="#06281E", width=125, height=36)[0],
            ],
        )
        open_dlg(dlg)

    def open_kalkulator_dialog(e=None):
        if check_lock():
            return
        trigger_sfx("click")
        target_name = state["team_a"] if state["active_team"] == "A" else state["team_b"]
        calc_items = []
        total_lbl = ft.Text("Total Hitungan: 0 poin", size=18, weight=ft.FontWeight.W_900, color="#FDE047")
        detail_lbl = ft.Text("Ketuk angka sisa batu di bawah untuk menjumlahkan:", size=11.5, color="#94A3B8")

        def sync_calc():
            s = sum(calc_items)
            total_lbl.value = f"Total Hitungan: {s} poin"
            detail_lbl.value = " + ".join(str(x) for x in calc_items) if calc_items else "Ketuk angka sisa batu di bawah untuk menjumlahkan:"
            page.update()

        def push_num(n: int):
            calc_items.append(n)
            trigger_sfx("click")
            sync_calc()

        def pop_num(_):
            if calc_items:
                calc_items.pop()
                trigger_sfx("click")
                sync_calc()

        def clear_calc(_):
            calc_items.clear()
            trigger_sfx("click")
            sync_calc()

        def apply_calc(_):
            tot = sum(calc_items)
            if tot <= 0:
                show_snack("Total masih 0 poin.")
                return
            close_dlg(dlg)
            apply_points(state["active_team"], tot, f"KALKULATOR ({'+'.join(str(x) for x in calc_items)})")

        pad_rows = []
        for row_nums in [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]:
            pad_rows.append(
                ft.Row(
                    [
                        make_pill(f"+{n}", lambda _, v=n: push_num(v), bgcolor="#1E293B", border_color="#334155", expand=True, height=38)[0]
                        for n in row_nums
                    ],
                    spacing=6,
                )
            )

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text(f"🧮 Kalkulator Sisa Batu → {target_name}", size=16, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                [
                    ft.Container(
                        padding=10,
                        border_radius=10,
                        bgcolor="#0F172A",
                        border=border_all(1, "#334155"),
                        content=ft.Column([total_lbl, detail_lbl], spacing=4, tight=True),
                    ),
                    *pad_rows,
                    ft.Row(
                        [
                            make_pill("Hapus 1", pop_num, bgcolor="#334155", expand=True, height=34)[0],
                            make_pill("Reset 0", clear_calc, bgcolor="#7F1D1D", expand=True, height=34)[0],
                        ],
                        spacing=6,
                    ),
                ],
                tight=True,
                spacing=8,
                width=350,
            ),
            actions=[
                make_pill("Batal", lambda _: close_dlg(dlg), bgcolor="transparent", color="#94A3B8", width=80, height=36)[0],
                make_pill("Tambahkan ke Skor", apply_calc, bgcolor="#10B981", color="#06281E", width=155, height=36)[0],
            ],
        )
        open_dlg(dlg)

    # =========================================================================
    # 3. POPUP BALAK PEMBUKA, KOREKSI, PELANGGARAN, SETUP, PDF A4, ARSIP
    # =========================================================================
    def open_balak_dialog(e=None):
        if check_lock():
            return
        trigger_sfx("click")

        def pilih_balak(val: int):
            state["balak_num"] = val
            close_dlg(dlg)
            add_log(f"Pembuka Balak {val}-{val} diumumkan wasit")
            trigger_sfx("beep")
            trigger_voice(f"balak_{val}")
            refresh_ui()

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text("Pilih Balak Pembuka Ronde", size=16, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                [
                    make_pill(
                        f"BALAK {i}-{i}",
                        lambda _, v=i: pilih_balak(v),
                        bgcolor="#1E293B",
                        color="#FDE047",
                        border_color="#475569",
                        width=260,
                        height=38,
                    )[0]
                    for i in range(6, -1, -1)
                ],
                tight=True,
                spacing=6,
            ),
            actions=[make_pill("Tutup", lambda _: close_dlg(dlg), width=90, height=34)[0]],
        )
        open_dlg(dlg)

    def open_koreksi_dialog(e=None):
        if check_lock():
            return
        trigger_sfx("click")
        sa_tf = ft.TextField(label=f"Skor {state['team_a']}", value=str(state["score_a"]), keyboard_type=ft.KeyboardType.NUMBER, dense=True)
        sb_tf = ft.TextField(label=f"Skor {state['team_b']}", value=str(state["score_b"]), keyboard_type=ft.KeyboardType.NUMBER, dense=True)
        seta_tf = ft.TextField(label=f"Set {state['team_a']}", value=str(state["sets_a"]), keyboard_type=ft.KeyboardType.NUMBER, dense=True)
        setb_tf = ft.TextField(label=f"Set {state['team_b']}", value=str(state["sets_b"]), keyboard_type=ft.KeyboardType.NUMBER, dense=True)
        reason_tf = ft.TextField(label="Catatan Koreksi Wasit", value="Koreksi hitungan batu", dense=True)

        def apply_koreksi(_):
            try:
                nsa = max(0, int(sa_tf.value or "0"))
                nsb = max(0, int(sb_tf.value or "0"))
                nseta = max(0, int(seta_tf.value or "0"))
                nsetb = max(0, int(setb_tf.value or "0"))
            except ValueError:
                show_snack("Angka koreksi tidak valid.")
                return
            save_snapshot()
            state["score_a"] = nsa
            state["score_b"] = nsb
            state["sets_a"] = nseta
            state["sets_b"] = nsetb
            state["match_over"] = nseta >= target_sets() or nsetb >= target_sets()
            add_log(f"KOREKSI WASIT ({reason_tf.value}): {state['team_a']} {nsa} (Set {nseta}) | {state['team_b']} {nsb} (Set {nsetb})")
            close_dlg(dlg)
            trigger_sfx("beep")
            refresh_ui()
            show_snack("Koreksi skor berhasil disimpan.")

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text("Koreksi Manual Wasit", size=16, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                [ft.Row([sa_tf, sb_tf], spacing=8), ft.Row([seta_tf, setb_tf], spacing=8), reason_tf],
                tight=True,
                spacing=8,
                width=340,
            ),
            actions=[
                make_pill("Batal", lambda _: close_dlg(dlg), width=85, height=36)[0],
                make_pill("Simpan Koreksi", apply_koreksi, bgcolor="#10B981", color="#06281E", width=135, height=36)[0],
            ],
        )
        open_dlg(dlg)

    def open_pelanggaran_dialog(e=None):
        if check_lock():
            return
        if state["match_over"]:
            show_snack("Pertandingan sudah selesai.")
            return
        trigger_sfx("sfx_whistle")

        off_sel = {"val": state["active_team"]}
        btn_oa, lbl_oa = make_pill(f"Pelanggar: {state['team_a']}", None, bgcolor="#EF4444", color="#FFFFFF", expand=True, height=36)
        btn_ob, lbl_ob = make_pill(f"Pelanggar: {state['team_b']}", None, bgcolor="#1E293B", color="#94A3B8", expand=True, height=36)

        def set_off(c: str):
            off_sel["val"] = c
            btn_oa.bgcolor = "#EF4444" if c == "A" else "#1E293B"
            lbl_oa.color = "#FFFFFF" if c == "A" else "#94A3B8"
            btn_ob.bgcolor = "#3B82F6" if c == "B" else "#1E293B"
            lbl_ob.color = "#FFFFFF" if c == "B" else "#94A3B8"
            page.update()

        btn_oa.on_click = lambda _: set_off("A")
        btn_ob.on_click = lambda _: set_off("B")
        set_off(off_sel["val"])

        def hukum(jenis: str):
            offender = off_sel["val"]
            beneficiary = "B" if offender == "A" else "A"
            off_name = state["team_a"] if offender == "A" else state["team_b"]
            close_dlg(dlg)
            trigger_fx("penalty_transfer", "right" if beneficiary == "B" else "left")

            if jenis == "ringan":
                trigger_sfx("sfx_whistle")
                trigger_voice("ringan")
                add_log(f"PERINGATAN RINGAN untuk {off_name}")
                refresh_ui()
            elif jenis == "p11":
                trigger_voice("penalti_11")
                apply_points(beneficiary, 11, f"PENALTI +11 ({off_name})", ignore_modifiers=True, advance_round=False)
            elif jenis == "p25":
                trigger_voice("penalti_25")
                apply_points(beneficiary, 25, f"PENALTI +25 ({off_name})", ignore_modifiers=True, advance_round=False)
            elif jenis == "pass50":
                trigger_voice("pass_palsu_50")
                apply_points(beneficiary, 50, f"PASS PALSU +50 ({off_name})", ignore_modifiers=True, advance_round=False)
            elif jenis == "pass_set":
                save_snapshot()
                trigger_voice("pass_palsu_kalah")
                finish_set(beneficiary, f"PASS PALSU BERAT ({off_name})")
                refresh_ui()
            elif jenis == "wo":
                save_snapshot()
                trigger_voice("wo")
                finish_set(beneficiary, f"WALKOVER ({off_name})", force_match_win=True)
                refresh_ui()

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text("⚖ Pelanggaran & Penalti ORADO", size=16, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                [
                    ft.Row([btn_oa, btn_ob], spacing=6),
                    make_pill("Peringatan Ringan", lambda _: hukum("ringan"), width=310, height=36)[0],
                    make_pill("Penalti +11 Poin ke Lawan", lambda _: hukum("p11"), bgcolor="#991B1B", width=310, height=36)[0],
                    make_pill("Penalti +25 Poin ke Lawan", lambda _: hukum("p25"), bgcolor="#B91C1C", width=310, height=36)[0],
                    make_pill("Pass Palsu (+50 Poin ke Lawan)", lambda _: hukum("pass50"), bgcolor="#B45309", width=310, height=36)[0],
                    make_pill("Pass Palsu Berat (Kalah Set)", lambda _: hukum("pass_set"), bgcolor="#DC2626", width=310, height=36)[0],
                    make_pill("Walkover / Diskualifikasi (Kalah Laga)", lambda _: hukum("wo"), bgcolor="#7F1D1D", width=310, height=36)[0],
                ],
                tight=True,
                spacing=6,
                width=320,
            ),
            actions=[make_pill("Tutup", lambda _: close_dlg(dlg), width=90, height=34)[0]],
        )
        open_dlg(dlg)

    def open_setup_dialog(e=None):
        if check_lock():
            return
        trigger_sfx("click")

        mode_sel = {"val": state["match_mode"]}
        fmt_sel = {"val": state["format"]}
        dur_sel = {"val": state["timer_preset"]}

        btn_2v2, lbl_2v2 = make_pill("2 VS 2 (Kiri & Kanan)", None, expand=True, height=34)
        btn_1v1, lbl_1v1 = make_pill("1 VS 1 (Tunggal)", None, expand=True, height=34)
        btn_bo3, lbl_bo3 = make_pill("BO3 (2 Set)", None, expand=True, height=34)
        btn_bo5, lbl_bo5 = make_pill("BO5 (3 Set)", None, expand=True, height=34)

        dur_pills = {}
        for sec_v, sec_lbl in [(30, "30s"), (45, "45s"), (60, "60s"), (300, "5m")]:
            b, l = make_pill(sec_lbl, None, expand=True, height=32)
            dur_pills[sec_v] = (b, l)

        ev_tf = ft.TextField(label="Nama Kejuaraan / Event", value=state["event_name"], dense=True)
        table_tf = ft.TextField(label="Nomor Meja", value=state["table_no"], dense=True)
        stage_tf = ft.TextField(label="Babak / Stage", value=state["stage_name"], dense=True)
        ta_tf = ft.TextField(label="Nama Tim Merah", value=state["team_a"], dense=True)
        pa1_tf = ft.TextField(label="Pemain 1 Merah", value=state["player_a1"], dense=True)
        pa2_tf = ft.TextField(label="Pemain 2 Merah", value=state["player_a2"], dense=True)
        tb_tf = ft.TextField(label="Nama Tim Biru", value=state["team_b"], dense=True)
        pb1_tf = ft.TextField(label="Pemain 1 Biru", value=state["player_b1"], dense=True)
        pb2_tf = ft.TextField(label="Pemain 2 Biru", value=state["player_b2"], dense=True)
        ref_tf = ft.TextField(label="Nama Wasit", value=state["ref_name"], dense=True)
        red_tf = ft.TextField(label="Kapten Merah", value=state["red_name"], dense=True)
        blue_tf = ft.TextField(label="Kapten Biru", value=state["blue_name"], dense=True)

        def sync_setup():
            m = mode_sel["val"]
            btn_2v2.bgcolor = "#10B981" if m == "2V2" else "#1E293B"
            lbl_2v2.color = "#06281E" if m == "2V2" else "#E2E8F0"
            btn_1v1.bgcolor = "#10B981" if m == "1V1" else "#1E293B"
            lbl_1v1.color = "#06281E" if m == "1V1" else "#E2E8F0"
            pa2_tf.visible = m == "2V2"
            pb2_tf.visible = m == "2V2"

            f = fmt_sel["val"]
            btn_bo3.bgcolor = "#38BDF8" if f == "BO3" else "#1E293B"
            lbl_bo3.color = "#06281E" if f == "BO3" else "#E2E8F0"
            btn_bo5.bgcolor = "#38BDF8" if f == "BO5" else "#1E293B"
            lbl_bo5.color = "#06281E" if f == "BO5" else "#E2E8F0"

            for sv, (bc, lc) in dur_pills.items():
                act = dur_sel["val"] == sv
                bc.bgcolor = "#FACC15" if act else "#1E293B"
                lc.color = "#0F172A" if act else "#E2E8F0"

        btn_2v2.on_click = lambda _: (mode_sel.update({"val": "2V2"}), sync_setup(), page.update())
        btn_1v1.on_click = lambda _: (mode_sel.update({"val": "1V1"}), sync_setup(), page.update())
        btn_bo3.on_click = lambda _: (fmt_sel.update({"val": "BO3"}), sync_setup(), page.update())
        btn_bo5.on_click = lambda _: (fmt_sel.update({"val": "BO5"}), sync_setup(), page.update())
        for sv, (bc, _) in dur_pills.items():
            bc.on_click = lambda _, v=sv: (dur_sel.update({"val": v}), sync_setup(), page.update())
        sync_setup()

        def simpan(_):
            state["event_name"] = (ev_tf.value or "KEJUARAAN DOMINO ORADO").strip().upper()
            state["table_no"] = (table_tf.value or "MEJA 01").strip().upper()
            state["stage_name"] = (stage_tf.value or "PENYISIHAN").strip().upper()
            state["match_mode"] = mode_sel["val"]
            state["format"] = fmt_sel["val"]
            state["timer_preset"] = dur_sel["val"]
            if not state["timer_running"]:
                state["timer_sec"] = state["timer_preset"]
                state["warned_10s"] = False
            state["team_a"] = (ta_tf.value or "TIM MERAH").strip().upper()
            state["player_a1"] = (pa1_tf.value or "Pemain A1").strip()
            state["player_a2"] = (pa2_tf.value or "Rekan A2").strip()
            state["team_b"] = (tb_tf.value or "TIM BIRU").strip().upper()
            state["player_b1"] = (pb1_tf.value or "Lawan Kiri").strip()
            state["player_b2"] = (pb2_tf.value or "Lawan Kanan").strip()
            state["ref_name"] = (ref_tf.value or "WASIT UTAMA").strip().upper()
            state["red_name"] = (red_tf.value or "KAPTEN MERAH").strip().upper()
            state["blue_name"] = (blue_tf.value or "KAPTEN BIRU").strip().upper()
            close_dlg(dlg)
            add_log(f"Setup Meja: {state['team_a']} vs {state['team_b']} ({state['match_mode']} • {state['format']})")
            refresh_ui()

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text("⚙ Setup Pertandingan & Pemain", size=16, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                [
                    ft.Row([btn_2v2, btn_1v1], spacing=6),
                    ft.Row([btn_bo3, btn_bo5], spacing=6),
                    ft.Row([dur_pills[k][0] for k in [30, 45, 60, 300]], spacing=5),
                    ev_tf,
                    ft.Row([table_tf, stage_tf], spacing=6),
                    ta_tf,
                    ft.Row([pa1_tf, pa2_tf], spacing=6),
                    tb_tf,
                    ft.Row([pb1_tf, pb2_tf], spacing=6),
                    ref_tf,
                    ft.Row([red_tf, blue_tf], spacing=6),
                ],
                tight=True,
                spacing=7,
                width=360,
                scroll=ft.ScrollMode.AUTO,
            ),
            actions=[
                make_pill("Batal", lambda _: close_dlg(dlg), width=85, height=36)[0],
                make_pill("Simpan", simpan, bgcolor="#10B981", color="#06281E", width=110, height=36)[0],
            ],
        )
        open_dlg(dlg)

    def open_berita_acara_dialog(e=None):
        trigger_sfx("click")
        btn_ref, lbl_ref = make_pill(f"Wasit: {state['ref_dec']}", None, height=33)
        btn_red, lbl_red = make_pill(f"Merah: {state['red_dec']}", None, height=33)
        btn_blu, lbl_blu = make_pill(f"Biru: {state['blue_dec']}", None, height=33)

        def sync_signs():
            lbl_ref.value = f"Wasit: {state['ref_dec']}"
            btn_ref.bgcolor = "#059669" if state["ref_dec"] == "SAH ✓" else "#1E293B"
            lbl_red.value = f"Merah: {state['red_dec']}"
            btn_red.bgcolor = "#059669" if state["red_dec"] == "SAH ✓" else "#1E293B"
            lbl_blu.value = f"Biru: {state['blue_dec']}"
            btn_blu.bgcolor = "#059669" if state["blue_dec"] == "SAH ✓" else "#1E293B"

        def toggle_sign(k: str):
            state[k] = "SAH ✓" if state[k] != "SAH ✓" else "BELUM SAH"
            trigger_sfx("beep")
            sync_signs()
            page.update()

        btn_ref.on_click = lambda _: toggle_sign("ref_dec")
        btn_red.on_click = lambda _: toggle_sign("red_dec")
        btn_blu.on_click = lambda _: toggle_sign("blue_dec")
        sync_signs()

        def export_pdf(_):
            send_bridge("export_pdf_a4", build_report_payload())
            show_snack("Membuka Berita Acara PDF A4 Resmi...")

        def export_txt(_):
            p = build_report_payload()
            lines = (
                [
                    "====================================================",
                    "ORGANISASI DOMINO INDONESIA (ORADO)",
                    "BERITA ACARA HASIL PERTANDINGAN RESMI",
                    "====================================================",
                    f"Turnamen    : {p['event_name']}",
                    f"Waktu Cetak : {p['timestamp']}",
                    f"Meja / Babak: {p['table_no']} • {p['stage_name']} ({p['match_mode']} • {p['format']})",
                    f"Tim Merah   : {p['team_a']} -> Set {p['sets_a']} | Poin {p['score_a']}",
                    f"Tim Biru    : {p['team_b']} -> Set {p['sets_b']} | Poin {p['score_b']}",
                    f"Status Laga : {p['status_label']}",
                    f"Wasit       : {p['ref_name']} [{p['ref_dec']}]",
                    f"Kapten Merah: {p['red_name']} [{p['red_dec']}]",
                    f"Kapten Biru : {p['blue_name']} [{p['blue_dec']}]",
                    "----------------------------------------------------",
                ]
                + (p["set_summary"] or ["-"])
                + ["----------------------------------------------------"]
                + (p["logs"] or ["-"])
            )
            send_bridge(
                "export_txt",
                {
                    "filename": f"BeritaAcara_ORADO_{state['table_no'].replace(' ', '_')}.txt",
                    "text": "\n".join(lines),
                },
            )
            show_snack("File TXT Berita Acara diunduh.")

        log_preview = "\n".join(state["logs"][:15]) if state["logs"] else "Belum ada catatan pertandingan."
        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text("📋 Berita Acara & Ekspor PDF A4 Resmi", size=16, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                [
                    ft.Text(f"{state['table_no']} • {state['stage_name']} ({state['match_mode']} • {state['format']})", size=12, weight=ft.FontWeight.BOLD),
                    ft.Text(f"{state['team_a']}: Set {state['sets_a']} | Poin {state['score_a']}", color="#F87171", weight=ft.FontWeight.BOLD),
                    ft.Text(f"{state['team_b']}: Set {state['sets_b']} | Poin {state['score_b']}", color="#60A5FA", weight=ft.FontWeight.BOLD),
                    ft.Row([btn_ref, btn_red, btn_blu], wrap=True, spacing=5),
                    ft.Container(
                        content=ft.Text(log_preview, size=11, selectable=True),
                        bgcolor="#0B0F19",
                        padding=8,
                        border_radius=8,
                        height=135,
                    ),
                ],
                tight=True,
                spacing=7,
                width=370,
            ),
            actions=[
                make_pill("Tutup", lambda _: close_dlg(dlg), width=72, height=36)[0],
                make_pill("Arsipkan", lambda _: (archive_current_match(False), refresh_ui()), bgcolor="#334155", width=85, height=36)[0],
                make_pill("TXT", export_txt, bgcolor="#0284C7", width=62, height=36)[0],
                make_pill("PDF A4 Resmi", export_pdf, bgcolor="#10B981", color="#06281E", width=118, height=36)[0],
            ],
        )
        open_dlg(dlg)

    def open_archive_dialog(e=None):
        trigger_sfx("click")
        list_col = ft.Column(tight=True, spacing=6, width=370, height=250, scroll=ft.ScrollMode.AUTO)

        def rebuild():
            list_col.controls.clear()
            if not state["archive"]:
                list_col.controls.append(ft.Text("Belum ada pertandingan tersimpan di Arsip.", size=12, color="#94A3B8"))
            else:
                for idx, rec in enumerate(state["archive"]):
                    txt = (
                        f"#{idx + 1} • {rec['timestamp']} • {rec['table_no']}\n"
                        f"{rec['team_a']} [{rec['sets_a']}] ({rec['score_a']}) vs {rec['team_b']} [{rec['sets_b']}] ({rec['score_b']})\n"
                        f"{rec['status_label']}"
                    )
                    list_col.controls.append(
                        ft.Container(
                            bgcolor="#0B0F19",
                            border=border_all(1, "#334155"),
                            border_radius=8,
                            padding=8,
                            content=ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text(txt, size=11, expand=True),
                                    make_pill(
                                        "PDF A4",
                                        lambda _, r=rec: send_bridge("export_pdf_a4", r),
                                        bgcolor="#10B981",
                                        color="#06281E",
                                        width=72,
                                        height=32,
                                        font_size=10.5,
                                    )[0],
                                ],
                            ),
                        )
                    )

        rebuild()
        title_txt = ft.Text(f"📖 Arsip & Riwayat Laga ({len(state['archive'])})", size=16, weight=ft.FontWeight.BOLD)

        def save_now(_):
            archive_current_match(False)
            title_txt.value = f"📖 Arsip & Riwayat Laga ({len(state['archive'])})"
            rebuild()
            refresh_ui()

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=title_txt,
            content=list_col,
            actions=[
                make_pill("Simpan Laga Ini", save_now, bgcolor="#0284C7", width=130, height=36)[0],
                make_pill("Tutup", lambda _: close_dlg(dlg), width=80, height=36)[0],
            ],
        )
        open_dlg(dlg)

    def open_input_menu_dialog(e=None):
        if check_lock():
            return
        trigger_sfx("click")
        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text("Menu Input & Kontrol Cepat", size=16, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                [
                    make_pill("🔢 Input Manual Poin (1–13)", lambda _: (close_dlg(dlg), open_manual_1_13_dialog()), bgcolor="#0F3D3E", color="#5EEAD4", width=310, height=38)[0],
                    make_pill("🧮 Kalkulator Penjumlahan Sisa Batu", lambda _: (close_dlg(dlg), open_kalkulator_dialog()), bgcolor="#1E293B", color="#38BDF8", width=310, height=38)[0],
                    make_pill("★ 7 Balak (Kunci 101 Poin Set)", lambda _: (close_dlg(dlg), trigger_7balak()), bgcolor="#78350F", color="#FDE047", width=310, height=38)[0],
                    make_pill("🎲 Pilih Balak Pembuka (0-0 s/d 6-6)", lambda _: (close_dlg(dlg), open_balak_dialog()), bgcolor="#1E293B", color="#E2E8F0", width=310, height=38)[0],
                    make_pill("✎ Koreksi Manual Skor & Set", lambda _: (close_dlg(dlg), open_koreksi_dialog()), bgcolor="#0F766E", width=310, height=38)[0],
                    make_pill("🔄 Reset Pertandingan Baru", lambda _: (close_dlg(dlg), reset_match()), bgcolor="#7F1D1D", width=310, height=38)[0],
                ],
                tight=True,
                spacing=6,
                width=320,
            ),
            actions=[make_pill("Tutup", lambda _: close_dlg(dlg), width=90, height=34)[0]],
        )
        open_dlg(dlg)

    # =========================================================================
    # AKSI TOMBOL KONTROL
    # =========================================================================
    def select_team(t: str):
        if check_lock():
            return
        state["active_team"] = t
        trigger_sfx("click")
        refresh_ui()

    def toggle_turn_team(t: str):
        if check_lock():
            return
        state["turn_team"] = t
        trigger_sfx("click")
        refresh_ui()

    def set_1x(e=None):
        if check_lock():
            return
        state["x2_mode"] = False
        trigger_sfx("click")
        refresh_ui()

    def toggle_2x(e=None):
        if check_lock():
            return
        state["x2_mode"] = not state["x2_mode"]
        trigger_sfx("sfx_combo" if state["x2_mode"] else "click")
        if state["x2_mode"]:
            trigger_voice("2x")
        refresh_ui()

    def toggle_balak50(e=None):
        if check_lock():
            return
        state["balak50_mode"] = not state["balak50_mode"]
        trigger_sfx("sfx_combo" if state["balak50_mode"] else "click")
        if state["balak50_mode"]:
            trigger_voice("balak50")
        refresh_ui()

    def trigger_apollo(e=None):
        if check_lock() or state["match_over"]:
            return
        team = state["active_team"]
        save_snapshot()
        side = "left" if team == "A" else "right"
        tname = state["team_a"] if team == "A" else state["team_b"]
        trigger_sfx("sfx_apollo")
        trigger_voice("apollo")
        trigger_fx("apollo_pillar", side)
        trigger_lightning(side)
        if team == "A":
            state["sets_a"] = max(state["sets_a"], 2)
        else:
            state["sets_b"] = max(state["sets_b"], 2)
        state["match_over"] = True
        state["timer_running"] = False
        state["status_label"] = f"APOLLO! {tname} MENANG 2 SET LANGSUNG!"
        add_log(f"APOLLO! {tname} menang mutlak 2 set langsung")
        archive_current_match(silent=True)
        refresh_ui()

    def trigger_7balak(e=None):
        if check_lock() or state["match_over"]:
            return
        team = state["active_team"]
        side = "left" if team == "A" else "right"
        trigger_sfx("sfx_7balak")
        trigger_voice("7balak")
        trigger_fx("meteors_7balak", side)
        trigger_lightning(side)
        apply_points(team, 101, "7 BALAK KUNCI", ignore_modifiers=True, instant_win_set=True)

    def quick_penalty_11(e=None):
        if check_lock() or state["match_over"]:
            return
        team = state["active_team"]
        trigger_sfx("sfx_whistle")
        trigger_voice("penalti_11")
        apply_points(team, 11, "PENALTI +11", ignore_modifiers=True, advance_round=False)

    def do_undo(e=None):
        if check_lock():
            return
        if not state["history"]:
            show_snack("Tidak ada aksi untuk di-Undo.")
            return
        state.update(state["history"].pop())
        trigger_sfx("click")
        add_log("UNDO: Skor dikembalikan")
        refresh_ui()

    def reset_match(e=None):
        if check_lock():
            return
        save_snapshot()
        state["score_a"] = 0
        state["score_b"] = 0
        state["sets_a"] = 0
        state["sets_b"] = 0
        state["set_no"] = 1
        state["round_no"] = 1
        state["turn_team"] = "A"
        state["x2_mode"] = False
        state["balak50_mode"] = False
        state["match_over"] = False
        state["timer_sec"] = state["timer_preset"]
        state["timer_running"] = False
        state["warned_10s"] = False
        state["status_label"] = "PERTANDINGAN BARU DIMULAI"
        state["set_summary"] = []
        state["ref_dec"] = "BELUM SAH"
        state["red_dec"] = "BELUM SAH"
        state["blue_dec"] = "BELUM SAH"
        trigger_sfx("intro")
        add_log("RESET LAGA: Skor & Set kembali ke 0")
        refresh_ui()

    def cycle_timer_preset(e=None):
        if check_lock():
            return
        presets = [30, 45, 60, 300]
        cur = state["timer_preset"]
        nxt = presets[(presets.index(cur) + 1) % len(presets)] if cur in presets else 30
        state["timer_preset"] = nxt
        state["timer_sec"] = nxt
        state["timer_running"] = False
        state["warned_10s"] = False
        trigger_sfx("click")
        refresh_ui()

    def toggle_timer(e=None):
        if check_lock():
            return
        if state["timer_sec"] <= 0:
            state["timer_sec"] = state["timer_preset"]
            state["warned_10s"] = False
        state["timer_running"] = not state["timer_running"]
        trigger_sfx("beep" if state["timer_running"] else "click")
        refresh_ui()

    def stop_reset_timer(e=None):
        if check_lock():
            return
        state["timer_running"] = False
        state["timer_sec"] = state["timer_preset"]
        state["warned_10s"] = False
        trigger_sfx("click")
        refresh_ui()

    def toggle_lock(e=None):
        state["screen_locked"] = not state["screen_locked"]
        trigger_sfx("beep" if state["screen_locked"] else "click")
        show_snack("🔒 Layar DIKUNCI" if state["screen_locked"] else "🔓 Kunci layar DIBUKA")
        refresh_ui()

    def toggle_sound(e=None):
        state["sound_on"] = not state["sound_on"]
        if state["sound_on"]:
            trigger_sfx("sfx_big_score")
            trigger_voice("skor_besar")
            show_snack("Suara Wasit & Efek Bunyi AKTIF")
        else:
            show_snack("Suara DIMATIKAN")
        refresh_ui()

    def toggle_fullscreen(e=None):
        state["fullscreen"] = not state["fullscreen"]
        send_bridge("fullscreen", {"enabled": state["fullscreen"]})
        trigger_sfx("click")
        refresh_ui()

    def toggle_theme(e=None):
        state["daylight"] = not state["daylight"]
        page.theme_mode = ft.ThemeMode.LIGHT if state["daylight"] else ft.ThemeMode.DARK
        page.bgcolor = "#F1F5F9" if state["daylight"] else "#060A12"
        send_bridge("theme", {"daylight": state["daylight"]})
        trigger_sfx("click")
        refresh_ui()

    async def timer_worker():
        while True:
            await asyncio.sleep(1.0)
            if state["timer_running"] and state["timer_sec"] > 0:
                state["timer_sec"] -= 1
                if state["timer_sec"] == 10 and not state["warned_10s"]:
                    state["warned_10s"] = True
                    trigger_voice("10_detik")
                if 1 <= state["timer_sec"] <= 3:
                    trigger_sfx("tick_321")
                if state["timer_sec"] == 0:
                    state["timer_running"] = False
                    trigger_sfx("sfx_whistle")
                    trigger_voice("waktu_habis")
                    add_log("WAKTU GILIRAN HABIS")
                refresh_ui()

    # =========================================================================
    # KOMPONEN UI UTAMA (ARENA MERAH VS BIRU + DEK KONTROL 2 BARIS)
    # =========================================================================
    domino_pip_l = ft.Text("0", size=11, weight=ft.FontWeight.W_900, color="#DC2626")
    domino_pip_r = ft.Text("0", size=11, weight=ft.FontWeight.W_900, color="#DC2626")
    domino_tile_badge = ft.Container(
        on_click=open_balak_dialog,
        tooltip="Ketuk untuk ganti Balak Pembuka",
        bgcolor="#F8FAFC",
        border_radius=4,
        border=border_all(1, "#94A3B8"),
        padding=pad(4, 0, 4, 0),
        height=18,
        content=ft.Row(
            spacing=4,
            tight=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                domino_pip_l,
                ft.Container(width=1, height=12, bgcolor="#94A3B8"),
                domino_pip_r,
            ],
        ),
    )

    top_match_lbl = ft.Text(size=11.5, weight=ft.FontWeight.W_900, color="#38BDF8")
    top_round_lbl = ft.Text(size=10.5, weight=ft.FontWeight.BOLD, color="#E2E8F0")

    preset_pill, preset_pill_txt = make_pill("30s", cycle_timer_preset, bgcolor="#1E293B", color="#CBD5E1", height=28, width=42, font_size=11, radius=7, px=4)
    run_timer_pill, run_timer_txt = make_pill("▶ 30s", toggle_timer, bgcolor="#22C55E", color="#052E16", height=28, width=62, font_size=11, radius=7, px=4)
    stop_timer_pill, _ = make_pill("■", stop_reset_timer, bgcolor="#F59E0B", color="#451A03", height=28, width=30, font_size=11, radius=7, px=2)
    pen11_pill, _ = make_pill("+11", quick_penalty_11, bgcolor="#7F1D1D", color="#FCA5A5", border_color="#B91C1C", height=28, width=38, font_size=11, radius=7, px=4)

    timer_group = ft.Container(
        padding=pad(5, 3, 5, 3),
        border_radius=9,
        bgcolor="#0F172A",
        border=border_all(1, "#1E293B"),
        content=ft.Row(spacing=4, tight=True, controls=[preset_pill, run_timer_pill, stop_timer_pill, pen11_pill]),
    )

    sound_pill, sound_pill_txt = make_pill("🔊", toggle_sound, bgcolor="#10B981", color="#052E16", height=30, width=32, font_size=12, radius=7, px=2, tooltip="Suara Wasit")
    theme_pill, theme_pill_txt = make_pill("☀", toggle_theme, bgcolor="#1E293B", color="#FDE047", height=30, width=32, font_size=12, radius=7, px=2, tooltip="Mode Siang/Malam")
    sanksi_pill, _ = make_pill("⚖", open_pelanggaran_dialog, bgcolor="#1E293B", color="#93C5FD", height=30, width=32, font_size=12, radius=7, px=2, tooltip="Pelanggaran & Penalti")
    ba_pill, _ = make_pill("📋", open_berita_acara_dialog, bgcolor="#1E293B", color="#FDE047", height=30, width=32, font_size=12, radius=7, px=2, tooltip="Berita Acara & PDF A4")
    arch_hdr_pill, _ = make_pill("📖", open_archive_dialog, bgcolor="#1E293B", color="#CBD5E1", height=30, width=32, font_size=12, radius=7, px=2, tooltip="Arsip Laga")
    setup_pill, _ = make_pill("⚙", open_setup_dialog, bgcolor="#1E293B", color="#CBD5E1", height=30, width=32, font_size=12, radius=7, px=2, tooltip="Setup Meja & Pemain")
    fs_pill, _ = make_pill("🖥", toggle_fullscreen, bgcolor="#1E293B", color="#CBD5E1", height=30, width=32, font_size=12, radius=7, px=2, tooltip="Layar Penuh")
    lock_pill, lock_pill_txt = make_pill("🔓", toggle_lock, bgcolor="#1E293B", color="#94A3B8", height=30, width=32, font_size=12, radius=7, px=2, tooltip="Kunci Layar Wasit")

    emblem_badge = ft.Container(
        width=30,
        height=30,
        border_radius=8,
        bgcolor="#1E293B",
        border=border_all(1, "#F59E0B"),
        alignment=ft.Alignment(0, 0),
        content=ft.Text("🛡️", size=15),
    )

    top_bar = ft.Container(
        padding=pad(8, 4, 8, 4),
        border_radius=10,
        bgcolor="#0B111E",
        border=border_all(1, "#1E293B"),
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Row(
                    spacing=8,
                    controls=[
                        emblem_badge,
                        ft.Column(
                            spacing=2,
                            tight=True,
                            controls=[
                                top_match_lbl,
                                ft.Row(
                                    spacing=6,
                                    controls=[
                                        domino_tile_badge,
                                        ft.GestureDetector(on_tap=open_balak_dialog, content=top_round_lbl),
                                    ],
                                ),
                            ],
                        ),
                    ],
                ),
                ft.Row(
                    spacing=5,
                    controls=[
                        timer_group,
                        sound_pill,
                        theme_pill,
                        sanksi_pill,
                        ba_pill,
                        arch_hdr_pill,
                        setup_pill,
                        fs_pill,
                        lock_pill,
                    ],
                ),
            ],
        ),
    )

    set_badge_a_txt = ft.Text("SET 0", size=11, weight=ft.FontWeight.BOLD, color="#FFFFFF")
    set_badge_b_txt = ft.Text("SET 0", size=11, weight=ft.FontWeight.BOLD, color="#FFFFFF")

    jalan_badge_a = ft.Container(
        on_click=lambda _: toggle_turn_team("A"),
        bgcolor="#7F1D1D",
        border=border_all(1, "#FCA5A5"),
        padding=pad(8, 3, 8, 3),
        border_radius=10,
        visible=True,
        content=ft.Text("🀄 JALAN", size=10.5, weight=ft.FontWeight.BOLD, color="#FEF08A"),
    )
    jalan_badge_b = ft.Container(
        on_click=lambda _: toggle_turn_team("B"),
        bgcolor="#1E3A8A",
        border=border_all(1, "#93C5FD"),
        padding=pad(8, 3, 8, 3),
        border_radius=10,
        visible=False,
        content=ft.Text("🀄 JALAN", size=10.5, weight=ft.FontWeight.BOLD, color="#FEF08A"),
    )

    crit_badge_a = ft.Container(
        content=ft.Text("🔥 KRITIS ≥85", size=10.5, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
        bgcolor="#DC2626",
        padding=pad(8, 3, 8, 3),
        border_radius=10,
        visible=False,
    )
    crit_badge_b = ft.Container(
        content=ft.Text("🔥 KRITIS ≥85", size=10.5, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
        bgcolor="#DC2626",
        padding=pad(8, 3, 8, 3),
        border_radius=10,
        visible=False,
    )

    aktif_badge_a = ft.Container(
        bgcolor="#991B1B",
        border=border_all(1, "#FCA5A5"),
        padding=pad(9, 3, 9, 3),
        border_radius=10,
        visible=True,
        content=ft.Text("● AKTIF INPUT", size=10.5, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
    )
    aktif_badge_b = ft.Container(
        bgcolor="#1E40AF",
        border=border_all(1, "#93C5FD"),
        padding=pad(9, 3, 9, 3),
        border_radius=10,
        visible=False,
        content=ft.Text("● AKTIF INPUT", size=10.5, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
    )

    team_a_lbl = ft.Text("TIM MERAH", size=18, weight=ft.FontWeight.W_900, color="#FFFFFF")
    roster_a_lbl = ft.Text("", size=11, color="#FECACA")
    score_a_lbl = ft.Text("0", size=92, weight=ft.FontWeight.W_900, color="#FFFFFF")
    sisa_a_lbl = ft.Text("Sisa 101 poin lagi", size=12, weight=ft.FontWeight.BOLD, color="#FFFFFF")

    team_b_lbl = ft.Text("TIM BIRU", size=18, weight=ft.FontWeight.W_900, color="#FFFFFF")
    roster_b_lbl = ft.Text("", size=11, color="#BFDBFE")
    score_b_lbl = ft.Text("0", size=92, weight=ft.FontWeight.W_900, color="#FFFFFF")
    sisa_b_lbl = ft.Text("Sisa 101 poin lagi", size=12, weight=ft.FontWeight.BOLD, color="#FFFFFF")

    prog_a_fill = ft.Container(height=4, bgcolor="#FFFFFF", border_radius=2, expand=1, visible=False)
    prog_a_rest = ft.Container(height=4, bgcolor="transparent", expand=100)
    prog_a_track = ft.Container(
        height=4,
        border_radius=2,
        bgcolor="#450A0A",
        content=ft.Row(spacing=0, controls=[prog_a_fill, prog_a_rest]),
    )

    prog_b_fill = ft.Container(height=4, bgcolor="#FFFFFF", border_radius=2, expand=1, visible=False)
    prog_b_rest = ft.Container(height=4, bgcolor="transparent", expand=100)
    prog_b_track = ft.Container(
        height=4,
        border_radius=2,
        bgcolor="#0F172A",
        content=ft.Row(spacing=0, controls=[prog_b_fill, prog_b_rest]),
    )

    card_a = ft.Container(
        expand=True,
        padding=12,
        border_radius=16,
        gradient=ft.LinearGradient(
            begin=ft.Alignment(-1, -1),
            end=ft.Alignment(1, 1),
            colors=["#B91C1C", "#7F1D1D", "#450A0A"],
        ),
        border=border_all(2.5, "#FFFFFF"),
        on_click=lambda _: select_team("A"),
        content=ft.Column(
            expand=True,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Row(
                            spacing=6,
                            controls=[
                                ft.Container(
                                    content=set_badge_a_txt,
                                    bgcolor="#7F1D1D",
                                    border=border_all(1, "#F87171"),
                                    padding=pad(9, 3, 9, 3),
                                    border_radius=10,
                                ),
                                jalan_badge_a,
                                crit_badge_a,
                            ],
                        ),
                        aktif_badge_a,
                    ],
                ),
                ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=2,
                    tight=True,
                    controls=[
                        team_a_lbl,
                        roster_a_lbl,
                        score_a_lbl,
                        ft.Container(
                            content=sisa_a_lbl,
                            bgcolor="#5C1318",
                            border=border_all(1, "#991B1B"),
                            padding=pad(16, 5, 16, 5),
                            border_radius=12,
                        ),
                    ],
                ),
                prog_a_track,
            ],
        ),
    )

    card_b = ft.Container(
        expand=True,
        padding=12,
        border_radius=16,
        gradient=ft.LinearGradient(
            begin=ft.Alignment(-1, -1),
            end=ft.Alignment(1, 1),
            colors=["#1D4ED8", "#1E3A8A", "#0F172A"],
        ),
        border=border_all(1.5, "#1E40AF"),
        on_click=lambda _: select_team("B"),
        content=ft.Column(
            expand=True,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Row(
                            spacing=6,
                            controls=[
                                ft.Container(
                                    content=set_badge_b_txt,
                                    bgcolor="#1E3A8A",
                                    border=border_all(1, "#60A5FA"),
                                    padding=pad(9, 3, 9, 3),
                                    border_radius=10,
                                ),
                                jalan_badge_b,
                                crit_badge_b,
                            ],
                        ),
                        aktif_badge_b,
                    ],
                ),
                ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=2,
                    tight=True,
                    controls=[
                        team_b_lbl,
                        roster_b_lbl,
                        score_b_lbl,
                        ft.Container(
                            content=sisa_b_lbl,
                            bgcolor="#172A56",
                            border=border_all(1, "#1D4ED8"),
                            padding=pad(16, 5, 16, 5),
                            border_radius=12,
                        ),
                    ],
                ),
                prog_b_track,
            ],
        ),
    )

    center_set_txt = ft.Text("🏆 SET 0 - 0", size=12, weight=ft.FontWeight.W_900, color="#FDE047")
    center_set_pill = ft.Container(
        bgcolor="#111827",
        border=border_all(1.5, "#F59E0B"),
        border_radius=14,
        padding=pad(12, 5, 12, 5),
        content=center_set_txt,
    )

    arena_stack = ft.Stack(
        expand=True,
        controls=[
            ft.Row(
                expand=True,
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[card_a, card_b],
            ),
            ft.Container(
                alignment=ft.Alignment(0, 0),
                content=center_set_pill,
            ),
        ],
    )

    sel_a_pill, sel_a_txt = make_pill("✓ TIM MERAH", lambda _: select_team("A"), bgcolor="#EF4444", color="#FFFFFF", height=34, px=12)
    sel_b_pill, sel_b_txt = make_pill("TIM BIRU", lambda _: select_team("B"), bgcolor="#111827", color="#94A3B8", height=34, px=12)

    x1_pill, x1_txt = make_pill("1x", set_1x, bgcolor="#10B981", color="#052E16", height=34, width=42)
    x2_pill, x2_txt = make_pill("2x Ujung", toggle_2x, bgcolor="#111827", color="#CBD5E1", height=34, px=11)
    b50_pill, b50_txt = make_pill("+50 Balak", toggle_balak50, bgcolor="#111827", color="#CBD5E1", height=34, px=11)

    deck_hint_txt = ft.Text("🎯 TIM MERAH • Mode 1x • Ketuk ▼ untuk input", size=11.5, color="#94A3B8", weight=ft.FontWeight.BOLD)
    deck_hint_box = ft.GestureDetector(on_tap=open_manual_1_13_dialog, content=deck_hint_txt)

    undo_pill, undo_txt = make_pill("↩ (0)", do_undo, bgcolor="#1E293B", color="#E2E8F0", border_color="#334155", height=34, px=11)
    more_pill, _ = make_pill("▼", open_input_menu_dialog, bgcolor="#0284C7", color="#FFFFFF", height=34, width=38)

    bottom_row_1 = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[
            ft.Row(
                spacing=6,
                controls=[sel_a_pill, sel_b_pill, x1_pill, x2_pill, b50_pill, deck_hint_box],
            ),
            ft.Row(
                spacing=6,
                controls=[undo_pill, more_pill],
            ),
        ],
    )

    quick_pts_list = [5, 10, 15, 20, 25, 30]
    quick_pt_ctrls = []
    for p_val in quick_pts_list:
        qb, qt = make_pill(
            f"+{p_val}",
            lambda _, pv=p_val: apply_points(state["active_team"], pv, f"POIN +{pv}"),
            bgcolor="#EF4444",
            color="#FFFFFF",
            height=42,
            expand=True,
            font_size=14,
            radius=9,
        )
        quick_pt_ctrls.append((qb, qt))

    beradu_pill, _ = make_pill(
        "⚔ Beradu",
        open_beradu_dialog,
        bgcolor="#0284C7",
        color="#FFFFFF",
        height=42,
        px=14,
        font_size=12.5,
        radius=9,
    )
    apollo_pill, _ = make_pill(
        "🚀 Apollo",
        trigger_apollo,
        bgcolor="#A855F7",
        color="#FFFFFF",
        height=42,
        px=14,
        font_size=12.5,
        radius=9,
    )

    bottom_row_2 = ft.Row(
        spacing=6,
        controls=[
            *[qb for qb, _ in quick_pt_ctrls],
            beradu_pill,
            apollo_pill,
        ],
    )

    bottom_deck = ft.Container(
        padding=pad(6, 5, 6, 5),
        border_radius=12,
        bgcolor="#090D16",
        border=border_all(1, "#1E293B"),
        content=ft.Column(spacing=6, tight=True, controls=[bottom_row_1, bottom_row_2]),
    )

    # =========================================================================
    # SINKRONISASI TAMPILAN UI
    # =========================================================================
    def refresh_ui():
        b_num = state["balak_num"]
        domino_pip_l.value = str(b_num) if b_num > 1 else ("•" if b_num == 1 else "0")
        domino_pip_r.value = str(b_num) if b_num > 1 else ("•" if b_num == 1 else "0")

        top_match_lbl.value = f"{state['table_no']} • {state['stage_name']} • {state['format']} • SET {state['set_no']}"
        top_round_lbl.value = f"RONDE {state['round_no']} • BALAK {b_num}-{b_num}"

        lock_pill_txt.value = "🔒" if state["screen_locked"] else "🔓"
        lock_pill.bgcolor = "#DC2626" if state["screen_locked"] else "#1E293B"
        lock_pill_txt.color = "#FFFFFF" if state["screen_locked"] else "#94A3B8"

        preset_pill_txt.value = f"{state['timer_preset']}s" if state["timer_preset"] < 60 else f"{state['timer_preset'] // 60}m"
        run_timer_txt.value = f"⏸ {state['timer_sec']}s" if state["timer_running"] else f"▶ {state['timer_sec']}s"
        run_timer_pill.bgcolor = "#F59E0B" if state["timer_running"] else "#22C55E"

        sound_pill_txt.value = "🔊" if state["sound_on"] else "🔇"
        sound_pill.bgcolor = "#10B981" if state["sound_on"] else "#475569"
        theme_pill_txt.value = "🌙" if state["daylight"] else "☀"

        set_badge_a_txt.value = f"SET {state['sets_a']}"
        set_badge_b_txt.value = f"SET {state['sets_b']}"
        center_set_txt.value = f"🏆 SET {state['sets_a']} - {state['sets_b']}"

        jalan_badge_a.visible = state["turn_team"] == "A"
        jalan_badge_b.visible = state["turn_team"] == "B"
        crit_badge_a.visible = state["score_a"] >= 85
        crit_badge_b.visible = state["score_b"] >= 85

        team_a_lbl.value = state["team_a"]
        team_b_lbl.value = state["team_b"]
        if state["match_mode"] == "2V2":
            roster_a_lbl.value = f"{state['player_a1']} & {state['player_a2']}"
            roster_b_lbl.value = f"{state['player_b1']} & {state['player_b2']}"
        else:
            roster_a_lbl.value = state["player_a1"]
            roster_b_lbl.value = state["player_b1"]

        score_a_lbl.value = str(state["score_a"])
        score_b_lbl.value = str(state["score_b"])

        rem_a = max(0, 101 - state["score_a"])
        rem_b = max(0, 101 - state["score_b"])
        sisa_a_lbl.value = "Mencapai 101 Poin!" if rem_a == 0 else f"Sisa {rem_a} poin lagi"
        sisa_b_lbl.value = "Mencapai 101 Poin!" if rem_b == 0 else f"Sisa {rem_b} poin lagi"

        pct_a = min(100, int((state["score_a"] / 101) * 100))
        prog_a_fill.visible = pct_a > 0
        prog_a_fill.expand = max(1, pct_a)
        prog_a_rest.expand = max(1, 100 - pct_a)

        pct_b = min(100, int((state["score_b"] / 101) * 100))
        prog_b_fill.visible = pct_b > 0
        prog_b_fill.expand = max(1, pct_b)
        prog_b_rest.expand = max(1, 100 - pct_b)

        is_a = state["active_team"] == "A"
        card_a.border = border_all(2.5, "#FFFFFF") if is_a else border_all(1.5, "#7F1D1D")
        card_b.border = border_all(2.5, "#FFFFFF") if not is_a else border_all(1.5, "#1E40AF")
        aktif_badge_a.visible = is_a
        aktif_badge_b.visible = not is_a

        sel_a_txt.value = f"✓ {state['team_a']}" if is_a else state["team_a"]
        sel_a_pill.bgcolor = "#EF4444" if is_a else "#111827"
        sel_a_txt.color = "#FFFFFF" if is_a else "#94A3B8"

        sel_b_txt.value = f"✓ {state['team_b']}" if not is_a else state["team_b"]
        sel_b_pill.bgcolor = "#2563EB" if not is_a else "#111827"
        sel_b_txt.color = "#FFFFFF" if not is_a else "#94A3B8"

        q_bg = "#EF4444" if is_a else "#2563EB"
        for qb, qt in quick_pt_ctrls:
            qb.bgcolor = q_bg
            qt.color = "#FFFFFF"

        x1_pill.bgcolor = "#10B981" if not state["x2_mode"] else "#111827"
        x1_txt.color = "#052E16" if not state["x2_mode"] else "#64748B"

        x2_pill.bgcolor = "#F59E0B" if state["x2_mode"] else "#111827"
        x2_txt.color = "#0F172A" if state["x2_mode"] else "#CBD5E1"

        b50_pill.bgcolor = "#059669" if state["balak50_mode"] else "#111827"
        b50_txt.color = "#FFFFFF" if state["balak50_mode"] else "#CBD5E1"

        active_name = state["team_a"] if is_a else state["team_b"]
        mode_parts = ["2x Ujung" if state["x2_mode"] else "1x"]
        if state["balak50_mode"]:
            mode_parts.append("+50 Balak")
        deck_hint_txt.value = f"🎯 {active_name} • Mode {' + '.join(mode_parts)} • Ketuk ▼ untuk input"

        undo_txt.value = f"↩ ({len(state['history'])})"

        page.update()

    page.add(
        ft.Column(
            expand=True,
            spacing=6,
            controls=[
                top_bar,
                arena_stack,
                bottom_deck,
            ],
        )
    )

    add_log("Papan Skor Resmi ORADO Domino 101 siap.")
    send_bridge("wakelock", {"enabled": True})
    refresh_ui()

    if hasattr(page, "run_task"):
        page.run_task(timer_worker)
    else:
        asyncio.create_task(timer_worker())


if __name__ == "__main__":
    if hasattr(ft, "run"):
        ft.run(main)
    else:
        ft.app(target=main)
