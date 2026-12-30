# Unreleased

Release notes for the next version, in the `changelog.txt` voice: short, friendly,
one bullet per area of the game, no file or function names. `/kpui-bugfix` and
`/kpui-feature` add a line here when a run finishes; edit freely. At release time
these bullets become the new `changelog.txt` entry and the list is emptied.

- Group Finder: a new Notifications entry watches for the groups you are looking for. Choose the filters for each category and how often to search, and get a chat message, an on-screen notification, or both when a matching group is posted. Notifications show the roles a group still needs, the chat message has a link that opens the group in the Group Finder so you can join it, and they can stay on while you are in a group.
- Event dates: the DownloadEventDates scripts are no longer in the add-on folder, because ESOUI does not accept script files. Get them from the add-on's GitHub page; the link is in the description.
- Sets browser: 25 sets that never showed up are now listed, including the class sets from the Infinite Archive and the Imperial City, Cyrodiil and solo monster sets. The source filter now lists every type of set on its own.
- Sets browser: the list of sets takes far less work to build.
- Sets browser: it now works like the Loot Log and the other tables. Pick a filter from a menu and see the filters in use above the list. Searching for a mix such as "light/medium" finds sets too.
- Sets browser: the drop mechanics of a set no longer show "nil" lines. Each one is listed once, by its name when there is no description.
- Sets browser: sending set items to chat uses the chat window you have chosen, so the gamepad chat no longer pops up when you use the keyboard chat. Sets that bind when picked up no longer offer items to request.
- Sets browser: six old dungeon sets that left the game, such as Treasures of the Earthforge, are no longer listed.
- Tables (sets, loot log, collectibles, Raidificator, character knowledge): one button clears all filters, and going back to a table returns to the row you were on. On screens with a single table, L1 and R1 change the sort column.
- Trading: the guild sales table in the guild store tooltip no longer goes missing after you look at an item that has none.
- Trading: the "Price (lot)" heading above your previous listings now shows whenever one of them is a stack, and a crafting part without an ATT price shows N/A instead of an earlier item's price.
- Trading: the dates of your previous listings and purchases are now in your own time zone; they could be a day off.
- Trading: the headings in the price tooltips now line up with their columns, and the number of lots shows for every quality once one was sold as a stack.
- Trading: in your previous listings, the period no longer runs into the price or onto the line below; the columns are as wide as their texts.
- Raidificator: sorting the achievements table by release now follows the year shown.
- Updating straight from a version older than 3.0.2 starts with default settings. Install 3.2.1 first to keep yours.
- Under the hood: small cleanups following the ESOUI review of 3.2.1.
