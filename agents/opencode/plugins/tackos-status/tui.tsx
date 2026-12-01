import { readFileSync } from "node:fs"
import { homedir } from "node:os"
import { join } from "node:path"
import { Plugin } from "@opencode/plugin/tui"

// The Active Loadout, and when the recap and the Retro last ran, in opencode's sidebar footer.
// The files change outside opencode, so the plugin reads them again on a timer.

const LIFE = join(homedir(), ".tackOS")
const REFRESH_MS = 30_000

const read = (relative: string): string => {
  try {
    return readFileSync(join(LIFE, relative), "utf8").trim()
  } catch {
    return ""
  }
}

const snapshot = () => ({
  loadout: read("loadouts/active") || "-",
  recap: read("recapped").slice(0, 10) || "never",
  retro: read("retro-since").slice(0, 10) || "never",
})

export default Plugin.define({
  id: "tackos.status",
  setup(context) {
    const [status, update] = context.storage.memory("status", { initial: snapshot() })
    const timer = setInterval(() => update((draft) => Object.assign(draft, snapshot())), REFRESH_MS)
    const removeSlot = context.ui.slot({
      append: "sidebar.footer",
      render: () => (
        <box id="tackos.status">
          <text fg={context.theme.text.muted}>tackOS {"{"}{status.loadout}{"}"}</text>
          <text fg={context.theme.text.muted}>recap {status.recap} · retro {status.retro}</text>
        </box>
      ),
    })
    return () => {
      clearInterval(timer)
      if (typeof removeSlot === "function") removeSlot()
    }
  },
})
