"""Demo launcher for PS4 PKG Streamer (for recording README showcase videos).

Uses the exact same CustomTkinter UI from enviar_pkgs_ps4.py and detects real/fake
.pkg files in this folder, while simulating:
- A fake PS4 on the local network (192.168.1.42:12801)
- A smooth 5-second package transfer with realistic Gigabit LAN speeds
"""

import os
import random
import sys
import time

import customtkinter as ctk

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import enviar_pkgs_ps4 as m  # noqa: E402

# Use an isolated AppData folder for the demo and a short 1s gap between queued games
m.WAIT_BETWEEN_PKGS_SEC = 1
_orig_get_appdata = m.get_appdata_config_path


def _demo_appdata_path(app_folder_name: str = "PS4PKGStreamerDemo") -> str:
    return _orig_get_appdata("PS4PKGStreamerDemo")


m.get_appdata_config_path = _demo_appdata_path

DEMO_FAKE_SIZES = {
    "Demo_SpiderMan_CUSA02299.pkg": int(46.20 * 1024**3),
    "Demo_GodOfWar_CUSA07408.pkg": int(44.60 * 1024**3),
    "Demo_Bloodborne_CUSA00900.pkg": int(27.80 * 1024**3),
    "Demo_EldenRing_DLC_CUSA28863.pkg": int(16.40 * 1024**3),
    "Demo_Bloodborne_Update_v1.09.pkg": int(9.35 * 1024**3),
    "Demo_HollowKnight_CUSA13632.pkg": int(4.15 * 1024**3),
}

_orig_enrich = m.LibraryStore._enrich_record


def _demo_enrich_record(self, rec: dict):
    _orig_enrich(self, rec)
    fname = os.path.basename(rec.get("path", ""))
    if fname in DEMO_FAKE_SIZES:
        rec["size"] = DEMO_FAKE_SIZES[fname]
        rec["disk_status"] = "OK"


m.LibraryStore._enrich_record = _demo_enrich_record


class DemoPs4PkgSenderGUI(m.Ps4PkgSenderGUI):
    """Identical UI with simulated PS4 discovery and 5-second transfer animation."""

    def _background_ps4_scan(self):
        time.sleep(1.5)
        fake_ps4 = [
            {
                "ip": "192.168.1.42",
                "port": 12801,
                "url": "http://192.168.1.42:12801",
                "label": "RPI v3.58",
            }
        ]
        self.root.after(0, lambda: self._on_scan_complete(fake_ps4))

    def _verify_active_ps4_rpi(self) -> bool:
        return self.active_ps4 is not None

    def _keepalive_loop(self):
        while self.is_sending and not self.stop_requested:
            time.sleep(0.5)

    def _check_installed_on_ps4(self, rec: dict):
        if not self.active_ps4:
            m.messagebox.showinfo("Modo Offline", "Conecte a um PS4 primeiro.", parent=self.root)
            return
        tid = rec.get("title_id") or "CUSA00000"
        m.messagebox.showinfo(
            "Não Instalado",
            f"ℹ️ O jogo '{rec['display_name']}' ({tid}) ainda NÃO está instalado no PS4.",
            parent=self.root,
        )

    def _transfer_single_queue_item(
        self, item: dict, item_idx: int, ps4_url: str, local_ip: str
    ) -> bool:
        total_size = max(1, int(item.get("size") or 1024 * 1024 * 1024))
        item["status"] = "enviando"
        item["progress"] = 0
        item["speed_text"] = "Iniciando..."
        self.root.after(0, self.render_queue_rows)
        self.root.after(
            0,
            lambda: self._set_footer(
                f"Enviando '{item['display_name']}' ({m.format_size(total_size)})..."
            ),
        )

        # Simulate 5.0 seconds total (20 steps x 0.25s)
        steps = 20
        step_sleep = 5.0 / steps
        for step in range(1, steps + 1):
            if self.stop_requested:
                item["status"] = "pendente"
                item["speed_text"] = "Interrompido"
                return False
            time.sleep(step_sleep)
            pct = int((step / steps) * 100)
            sim_speed_mb = random.uniform(98.5, 116.8)
            item["progress"] = min(99, pct) if step < steps else 100
            item["speed_text"] = f"{sim_speed_mb:.2f} MB/s"
            if step < steps:
                self.root.after(0, self.render_queue_rows)

        item["progress"] = 100
        item["status"] = "concluido"
        item["speed_text"] = "100% OK"
        self.sound.play("pkg_done")
        return True


def main():
    root = ctk.CTk()
    DemoPs4PkgSenderGUI(root, BASE_DIR)
    root.mainloop()


if __name__ == "__main__":
    main()
