# Unreleased

Release notes for the next version, in the `changelog.txt` voice: short, friendly,
one bullet per area of the game, no file or function names. `/kpui-bugfix` and
`/kpui-feature` add a line here when a run finishes; edit freely. At release time
these bullets become the new `changelog.txt` entry and the list is emptied.

- Better behaved alongside other add-ons: all of KelaPadUI Enhanced now lives in one global table, so it no longer leaves its names lying around in the game where other add-ons can collide with them.
- Follows ESOUI's add-on rules more closely: it now asks for LibSets 0.9.4 or newer, the trait research and trading history only wake up for the bags they care about, the guild store listing and provisioning hooks no longer get in the way of other add-ons' hooks, and the description credits every add-on and source we learned from.
- Settings and history now save under a name of their own, so they can never mix with the original KelaPadUI's. Your existing settings, trading history and fights move over by themselves the first time you log in.
- Companions: a new "Rapport changes in chat" option (on by default) lets you turn off the rapport lines in your chat window.
- Trait research: the Characters heading sits above the first character, like the game's own menus, so it no longer flashes as selected when you scroll down from the summary.
- Fight Stats: your gear in brief (armor weights, weapons on each bar, and sets) moved to the Summary page, next to your mundus and food; Loadout keeps the full piece-by-piece list.
