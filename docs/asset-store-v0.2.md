# Godot Asset Store listing copy · v0.2.0

Proposed title: **Godot Dev Toolkit: Coop Tester**

**Summary:** Catch duplicate items and diverging multiplayer state after a real localhost reconnect, straight from the Godot editor.

**Description:** Start a host and up to three clients, disconnect one player, and reconnect as that same player. Coop Tester compares the state observed by each peer before and after the reconnect. Run the healthy bundled demo to see PASS, then turn on the double-grant bug to see FAIL at the actual field. Each run writes a local JSON report. Snapshot values are redacted by default; field paths may remain.

Bring a trusted adapter scene to check your own game. The plugin does not automatically test arbitrary multiplayer games, simulate WAN conditions or promise deterministic replay. Scene Doctor and Localization Checker are included as separate editor tools. Requires a Godot 4 editor and Python 3.9+ on the editor's PATH; uses localhost, no cloud service or extra Python packages. Independent community project; MIT licensed.

**Install/demo:** Extract the editor ZIP at the project root, enable Godot Dev Toolkit, then choose Project → Tools → Coop Tester: Reconnect Lab…. The demo works in an empty project.

**AI assistance disclosure:** AI coding assistants helped implement and document the toolkit and design its release materials. The runnable demo uses synthetic fixtures, and the reported test results come from executing the software.

For the publisher: select only actually tested compatibility versions and attach the verified release ZIP and permission-cleared artwork. Do not paste internal notes into the description or describe a draft as approved.
