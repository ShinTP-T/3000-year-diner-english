"""The text of the player's manual. gen.py fills the marks and writes manual/manual.md.

@@NAME@@ = a table or list made by gen.py from the game's files; @@PIC name@@ = a picture of gallery.py.
Style: formal, third person, ASCII and the yen sign only; only rules that were checked in the game's data or program
(the evidence for each statement is kept in the project's private notes).
"""

TEXT = """
# 3,000-Year Diner - English Edition: Player's Manual

*An unofficial English guide to PSD's restaurant management game (Taiwanese edition, 2000).*

This manual is based on the game itself: its screens, its messages, its data files and its program. Where a rule could be
only partly confirmed, the text says "seems to". Names in **bold** are those shown on the screen. The tables at the end are
taken directly from the game's data files.

---

## 1. Quick start

The player owns a restaurant in one of the great ages of Japanese history. The player builds the restaurant, hires waiters
and cooks, chooses the dishes, sets the prices and then observes the day's trading. Good results earn stars, up to five in
each era, and the stars bring new dishes and furnishings.

1. **View a finished restaurant (optional).** The **Samples** menu opens five finished restaurants, one for each era that is
   offered at the start. **File > Save As...** should be used immediately, so that play continues on a copy.
2. **Start a restaurant.** Choose **New Restaurant** in the **Start Game** window. Enter a **Name** of at least 3 characters
   and choose the **Owner gender**.
3. **Choose an era** and confirm with **Choose Era**. The starting funds are \u00a54,000,000. Deposit and rent are the same in
   every era, so the choice is a matter of taste.
4. **Build the shell.** The settings windows now open one after another. Their pages are selected with the tabs at the top,
   and **OK** confirms a window and opens the next one. On **Change Exterior**, select an outer wall and an entrance and
   choose **Build** for each. On **Change Interior**, do the same for an interior wall and a floor. The game does not
   proceed until all four are built. The first designs are sufficient.
5. **Place the equipment.** On **Equipment**, a kitchen, a register and a restroom are required. **Drag the picture of an
   item onto the plan** and release it at the desired position. The arrows under the picture show the next item.
6. **Place the tables** on **Furnishings**, also by dragging. One is required; several in different sizes are advisable,
   because a group enters only if a free table is large enough for it.
7. **Hire staff** on **Hire Waiter** and **Hire Cook**: at least one waiter and one cook. Before 2 stars, four people in all
   may be employed.
8. **Set up the menu.** On **Set Up Menu**, select a dish and choose **Add to Menu**. At least one dish is required. The two
   drinks *Sage Sake* and *Sage Water*, under **Sake** and **Tea**, should be added as well, because guests complain if there
   is nothing to drink. On **Dish Settings**, the **Price (\u00a5)** and the **Order qty** of each dish should be checked.
9. **Check the Seating Layout.** Every table and the register need someone in charge.
10. **Check the General Settings:** the business hours and the day off.
11. **Open for business.** The day runs by itself. **Options > Game Speed > Fast** shortens it. Waiting guests can be seated,
    and orders and bills taken, by clicking (chapter 2).
12. **The Closing window** shows the results of the day. Its buttons give access to the settings for the next day.
    Afterwards, save with **File > Save**.

Some money should be held in reserve. Wages, rent and upkeep are due at the end of the month, and a month has only
**seven days** (chapter 9).

@@PIC era@@

---

## 2. Screens and menus

### The main window

The main picture shows the restaurant and the street outside. The small **Status** window shows the era, the name of the
restaurant, the date, the time, the **Total Funds**, **Guests today** and **Sales today**. Its lower lines show short
messages, such as the number of groups that wait for a table.

@@PIC street@@

@@PIC status@@

The waiters work on their own, but the player can help. The player's figure in the restaurant is the owner.

| Situation | What to click |
|---|---|
| A group waits at the entrance | The group, then a free table. The table must be cleared and large enough |
| Guests wish to order | The guests, then a waiter or the owner |
| Guests wish to pay | The guests at the register or the register, then a waiter or the owner |
| A table has not been cleared | The table, then a waiter or the owner |
| Guests sit at a table | The table: **Guest Status** opens |

**Guest Status** shows the **Party**, their **State**, how **Tired** they are and their **Order**. **Ask to Leave** sends
them away.

A click with the right mouse button in the main window opens the commands of the **Settings** menu.

### File

| Command | What it does |
|---|---|
| **New** (Ctrl+N) | Starts a new restaurant |
| **Open...** (Ctrl+O) | Loads a saved restaurant |
| **Save** (Ctrl+S), **Save As...** | Saves the restaurant |
| **Recent File** | Opens a restaurant that was used recently |
| **Exit** | Closes the game |

### Settings

| Command | What it does |
|---|---|
| **Restaurant Data** | Figures and reports |
| **General Settings** | Hours, day off, music, uniforms, building, furnishings, equipment, sage arts, repairs |
| **Choose Another Era** | Moves to another era |
| **Cleaning** | Cleaning duty and the cleaning arts |
| **Dishes/Menu** | The menu, prices, ingredients and order quantities |
| **Staff** | Hiring, wages and dismissal |
| **Advertising** | Advertisements |
| **Seating Layout** | Assignment of the staff to tables, and reserved tables |
| **Closing** | Closes the restaurant early for the rest of the day |

**While the restaurant is open, many settings are greyed out**, among them the business hours, the dishes, the wages, hiring
and repairs. They can be viewed but not changed. Changes are made after closing or before opening.

### Options, Dictionary, Samples and Help

- **Sound Effects** and **BGM** switch sound and music on and off. **Game Speed** is **Normal** or **Fast**. **Full Screen**
  (Alt+Enter or F11) switches between full screen and the window.
- **Dictionary > Great Cookbook** describes the dishes that the player has gained so far, arranged by cuisine. It covers
  every era in which the player has run a restaurant, up to the number of stars earned there.
- **Dictionary > Lives of the Great** plays a movie with short biographies of famous people of Japanese history. It is
  greyed out until 25 stars have been earned, five in each of the first five eras. Esc ends the movie.
- **Samples** opens the sample restaurants.
- **Help > About 3,000-Year Diner...** shows the credits.

### Restaurant Data

- **Today's Data**, **Yesterday's Data**, **This Week's Data** and **Overall Data:** guests, sales, purchases, profit and the
  most popular dishes. **This Week's Data** covers the current month of seven days.
- **Popularity and Rating:** the number of stars, the magazine features, the current and the best place in the local magazine
  and the **Local rating**.
- **Monthly Report**, **Financial Results** and **Last Year's Results:** income and expenses.

### A day, step by step

1. The **Opening** window shows the date, the weather, the outside temperature, the cost of the day's purchases and the
   reservations.
2. The restaurant is open. Guests enter, waiters seat them and take their orders, and the cooks prepare the dishes.
3. The **Closing** window shows guests, sales, purchases, profit, the average spending per guest and the five most popular
   dishes. The sales are added to the funds at this point. The **Notes** state what requires attention, and buttons lead to
   **General Settings**, **Cleaning**, **Menu**, **Staff** and **Advertising**.
4. **Your Restaurant's Level** shows which conditions for the next star have not yet been met.

@@PIC closing@@

---

## 3. Building and furnishing

Everything described in this chapter is a page of **Settings > General Settings**, except **Seating Layout**, which is a
separate command in the **Settings** menu.

### Walls, entrance and floor

**Change Exterior** contains the outer walls and the entrances, **Change Interior** the interior walls and the floors. The
**Cost** is paid at once, when **Build** is chosen, and the **Upkeep** every month. Each era has its own designs, and better
ones appear with more stars (Appendix C).

@@PIC exterior@@

### Equipment and repairs

A kitchen, a register and a restroom are required, and only one of each can be placed. All three wear out. A more expensive
item lasts longer: a register or a restroom one day for each \u00a55,000 of its price, a kitchen one day for each \u00a510,000
(Appendix C). In a new restaurant the first warning, for the restroom, therefore appears after about 16 days, and the
restroom must be repaired or replaced before 20 days have passed.

The **Notes** in the **Closing** window give a warning when four fifths of the time have passed: "The restroom is getting old.
Replace or repair it." **When an item is worn out, the restaurant cannot open.**

- **Repairs** costs a quarter of the purchase price and halves the age of the item. If an item is very old, one repair is not
  enough, and the game reports: "The item was not fully repaired. Buy a new one, or repair it again."
- Alternatively, a new item can be bought. From 2 stars, a better kitchen, register and restroom are available.

@@PIC equipment@@

### Sage arts

The arts of the sages protect the restaurant. They are bought on the page **Equipment**.

| Art | Price | Upkeep/mo | Protects against |
|---|---|---|---|
| **Basic Anti-Crime Art** | \u00a5400,000 | \u00a55,000 | Armed robbery |
| **Fireproof Art** | \u00a5400,000 | \u00a55,000 | The great damage of a kitchen fire |
| **Adv. Anti-Crime Art** | \u00a5800,000 | \u00a510,000 | Burglary at night |
| **Hire a Bodyguard** | \u00a52,000,000 | \u00a515,000 | Serious robbers, but only together with **Basic Anti-Crime Art** |

None of these dangers appears before 2 stars. **Fireproof Art** should be bought first, because a fire without it costs
\u00a5800,000. The arts apply to one restaurant and are lost when the player moves to another era.

### Furnishings

Tables have 1, 2, 4 or 6 seats. A second set of tables appears with 2 stars. Decorations add luxury, trend or comfort.

@@PIC furnishings@@

- Drag the picture of an item onto the plan. Items cannot overlap, and paths must be left clear. If a message such as "A
  waiter can't reach some tables. Please change the layout." appears, an item must be moved.
- A click with the right mouse button while an item is held turns it by a quarter.
- **Storage** holds items that are not in use. Only tables and decorations can be placed there.
- The **Upkeep** shown for tables, decorations and equipment is not charged in the monthly settlement. Only the four building
  parts, the sage arts and the cleaning arts are charged as upkeep.

### Seating Layout

The window decides where each waiter works. Click the triangle at a table, at the register or in the seating area and choose
the **Waiter** in charge. No table may be left without one, and neither may the register. With a larger staff, each waiter
should have a small area.

**Reserve** keeps a table for guests with a reservation, and **Unreserve** releases it. A click on a table with the right
mouse button offers the same commands. A reserved table is not used for other guests, so it should be released again.

@@PIC seating@@

---

## 4. Staff

### Hiring

Open **Settings > Staff**. **Hire Waiter** and **Hire Cook** show the candidates with their age, their experience and
**Asking/hr**, the hourly wage that they request. Choose **Hire** to engage a candidate. Each era has its own people, and all
of them can be hired from the first day (Appendix D).

Waiters and cooks together may number **4**. From **2 stars** the limit is **8**.

### Speed, charm and skill

| Ability | Who | What it does |
|---|---|---|
| **Speed** | Both | How fast the person works. A fast cook needs less time for a dish and prepares more dishes at once |
| **Charm** | Waiters | How pleasant guests find the service |
| **Skill** | Cooks | Improves the taste of the dishes |

The staff improve with practice, and a message reports when an ability rises. People with a high value under Learning in
Appendix D improve sooner. The fifth star requires a good average of cook skill and waiter speed.

Each cook has a cuisine in which the results are better, normally that of the cook's own era.

@@PIC staff@@

### Wages and morale

**Waiter Profile** and **Cook Profile** show the **Morale** as a face, and the **Wage/hr**, which can be changed. **Fire** ends
the contract.

- A raise has an immediate effect on the morale only if it at least doubles the wage: smaller raises change nothing at once.
  Any cut, however small, lowers the morale by 52 of 100 points and should be avoided.
- The wage that a person expects rises by 5 percent each January. Those who are paid at least the expected wage at that time
  become much more content.
- The messages "morale seems very low" and "seems to want to quit" require attention.
- From 3 stars, a waiter may also leave without warning (chapter 8).

Wages are paid for the hours worked, at the end of the month.

---

## 5. Dishes and stock

Open **Settings > Dishes/Menu**. Each era has a cuisine of its own, and new dishes appear with 1 to 5 stars (Appendix E). In
addition, *Sage Sake* and *Sage Water* are sold in every era. **Add to Menu** and **Remove** change the menu.

@@PIC dish@@

**Dish Settings** shows the settings of one dish:

| Setting | What it does |
|---|---|
| **Cost** | What the restaurant pays for the ingredients of one portion |
| **Price (\u00a5)** | What the guest pays |
| **Cooked by** | The cook in charge. A dish gains from the skill of its cook |
| **Standard time** | The usual time of preparation |
| **Cook time** | The time that the cook is to use. A fast cook needs less than this, a slow cook more |
| **Order qty** | The number of portions bought for each day |
| **In stock** | The number of portions still available |
| **Size** | The size of the portion |
| **Quality** | The quality of the ingredients |
| **Flavor**, **Oil**, **Secret** | The strength of the seasoning, the amount of oil and the use of the secret ingredient |

- With **Size** and **Quality** at the middle, a dish costs its standard cost and \u00a510. The cost rises and falls in
  proportion to both.
- **Quality** has the greatest influence on the value of a dish. A longer **Cook time** does not improve a dish: it seems to
  lower its value slightly and keeps the guests waiting.
- Tastes differ between guests. Their comments show in which direction a dish should be changed: "It's a bit bland...",
  "Maybe a little too much oil..." or "It just needs a little something more..."

### Stock

The ingredients for the full **Order qty** of every dish are bought each morning, and nothing is kept for the next day. A
quantity that is too large therefore costs money every day. If a quantity is too small, the dish runs out. When nothing is
left to serve, guests leave: "Not enough food. The guests got angry and left!" If the funds do not cover the ingredients of a
dish, that dish is not available on that day.

Events can change the cost of ingredients for about three days (chapter 8).

---

## 6. Hours, music and uniforms

The first page of **General Settings** contains the **Business Hours**, the **Day Off**, the **Background Music** and the
**Uniforms**.

- **Hours.** The restaurant opens at **5:00 or later**, closes at **23:00 or earlier** and is open for at most
  **13 hours** a day. A new restaurant is open from 11:00 to 21:00.
- **Day off.** There are no guests on a day off, but the day counts towards the month and the equipment continues to age.
- **Music.** The list contains @@TUNES@@ and a song by a guest performer.
- **Uniforms.** The uniforms of waiters and waitresses are chosen separately.

The guests may complain that it is cold or hot. The game has no setting for the room temperature.

---

## 7. Guests, stars, advertising and the press

### What guests want

Whether a group enters depends on several things: the fame of the restaurant, the strongest advertisement, the place in
the local magazine, the **Local rating**, the number of stars, the look of the building, the skill of the cooks, the prices, the
number of dishes on the menu and the number of groups already waiting. No
new group joins when ten are already waiting, when no table is large enough or when there is nothing left to serve.

Inside, the guests judge the atmosphere, the space, the food, the service, the prices, the temperature and the restroom. Their
comments are the best source of guidance. Guests who wait too long leave angry.

### Reservations

From 1 star, guests make reservations. The chance on each day is 10 percent for each star, and there can be as many
reservations as there are stars. The **Opening** window lists them. Half an hour before the guests arrive, a message gives
their number: a table of sufficient size should then be reserved in **Seating Layout** or kept free.

### Cleaning

The restroom and the restaurant become dirty separately. Open **Settings > Cleaning**.

- **Restroom:** on **Cleaning Status**, choose **Add Duty** to put members of the staff on the **Roster**, and set how
  often they clean. This should be done on the first day.
- **Restaurant:** on **Cleaning Arts**, choose a course and tick **Book Tomorrow**. The restaurant remains closed on the day
  of the cleaning, and the price is part of the upkeep at the end of the month.

| Course | Price | Effect |
|---|---|---|
| **Quick Sweep Art** | \u00a550,000 | Removes up to half of the dirt scale |
| **Deep Cleaning Art** | \u00a5300,000 | Removes all dirt |

A booking on the day before the day off costs no business day.

### Stars

A restaurant has 0 to 5 stars. The game compares its figures with the conditions each day after closing. All conditions for
a star must be met at the same time. If the results are good enough, several stars can be earned at once; only the bonus of
the highest one is then paid. A star is never
lost again. **Your Restaurant's Level** marks the conditions that are missing, and Appendix B lists all of them.

- For the first two stars, the total number of guests and the local rating matter most. A monthly loss of up to \u00a51,000,000
  is still accepted.
- From the third star, the monthly profit may not be negative, and the restaurant must have reached a certain place in the
  local magazine.
- The fifth star also requires sales, guests, a good staff and some **Awareness**. **Awareness** rises by 6 with each magazine
  report and with each visit by a famous guest.

Each new star brings new dishes and items, and a bonus at the next opening:

@@BONUS@@

The fourth bonus contains an error of the original game: the message and the books state \u00a54,000,000, but only \u00a5400,000 is
added to the funds.

### The local magazine

Each era has a local magazine. At the end of every month it compares the restaurant with 40 others and publishes the
**Local Magazine Ranking**. The place depends on the results of the month, the number of guests, the rating and the abilities
of the staff. The list shows the first 20 places. The restaurant's own place is shown up to 40; "Not ranked this month." means
that all 40 others were better. A good place brings a prize on the next day:

@@PRIZES@@

@@PIC event@@

### Advertising

**Settings > Advertising** lists the advertisements of the era. Each runs for 5 days and begins on the day after the booking;
**Advertise** starts it. The cost is paid at once. Several can run at the same time, but only the strongest has an effect.
For this reason, those that are no stronger than the current one cannot be chosen.

@@PIC advertising@@

@@ADS@@

The effect is a figure from the game's files that the game does not show. A high cost does not always mean a strong effect.
Advertising only brings people to the door; tables, staff and stock should be ready first.

---

## 8. Events and emergencies

"Again after" is the shortest time before the same event can return.

@@EVENTS@@

A fire is possible with and without the art, but the damage differs. If the player owns **Basic Anti-Crime Art**, the armed
robber still appears and leaves without the money.

From 2 stars, a restaurant with more than \u00a51,000,000 can lose half of its funds to serious robbers, or to a volcanic
eruption or an earthquake in the eras that have them. In the program, the two arts named in the table prevent all three. They
cost \u00a52,400,000 together and are therefore the most valuable purchase for a wealthy restaurant.

### Famous guests

Persons from Japanese history visit the restaurant once each, at a fixed time in the early afternoon. The visit takes place
if the restaurant has enough stars and guests are present at that moment. Each visit raises the **Awareness** by 6. The Future
has no such guests. Appendix F lists all visitors.

---

## 9. Money and month end

A month has seven days, and a year has twelve months. At the end of the month the **Monthly Report** settles the bills:

@@PIC report@@

| Entry | What it is |
|---|---|
| **Sales**, **Bonus** | Income from guests, and prizes and bonuses |
| **Ingredients** | The ingredients bought each morning |
| **Wages** | Hourly wages for the time worked |
| **Rent** | \u00a585,000 at the start. It can rise (chapter 8) |
| **Utilities** | 5 percent of the sales |
| **Supplies** | 4 percent of the sales |
| **Upkeep** | Walls, entrance, floor, sage arts and the cleaning arts |
| **Misc** | One-off spending, such as advertising |

Ingredients, building work, furnishings and advertising are paid for immediately. Wages, rent, utilities, supplies and
upkeep are deducted together at the end of the month, so sufficient funds must be available on that day.

### No loan

The files of the game contain a page for a loan, and **Interest Paid** appears in the reports, but the program never displays
that page. **A loan therefore cannot be taken in this game.** The remaining way to save money is to reduce the daily order
quantities and the staff. A move does not raise money: the new deposit is as high as the one returned, and a new restaurant
must be furnished.

---

## 10. Moving to another era

**Settings > Choose Another Era** opens the list of eras. The deposit of the current era is returned in full and the new one
is paid. The game warns that the items in the restaurant are lost, so the funds must be sufficient for a complete new
restaurant. The rank in the magazine, the awareness, running advertisements and the sage arts do not move with the player.

The stars earned in an era are kept. When the player returns, the building, the furnishings, the staff and the menu are as they
were left. **Total Guests**, **Local rating**, **Best local rank**, **Awareness** and the sage arts start again from zero, which
matters for the next star. On the setup screens,
only those things should be changed that need to be changed; everything else is confirmed with **OK**. This avoids paying
twice.

### The Great Cookbook and the Future

The aim of the game is to earn five stars in each of the five eras, 25 in all, which completes the **Great Cookbook**. The
event takes place at 4:00 in the morning and is followed by the ending movie.

The sixth era, the **Future**, is not on the list at the start. It appears once 25 stars have been earned. In the Future, the
dishes, the staff and the furnishings of all eras that the player has visited are available as well, up to the number of
stars earned there. The conditions for its stars are considerably higher (Appendix B).

---

## 11. Saving, full screen, troubleshooting

### Saving

- Saved restaurants are `.bi3` files. **File > Save** should be used after closing.
- A sample restaurant should be saved under a new name with **Save As...** before play continues.

### Full screen

**Options > Full Screen**, Alt+Enter or F11 switches between full screen and the window, and the game remembers the choice. Esc
also leaves full screen. The picture keeps its proportions, so black bars appear on wide screens. Esc skips a movie.

### Installing

The installer of the English edition requires a copy of the Taiwanese game that the player owns. It only reads that copy and
builds the English game in a new folder. No game files are included, and the project cannot help to obtain the game. The
installer is not digitally signed.

### Problems

| Problem | What to do |
|---|---|
| "No exterior wall selected." (or entrance, interior wall, floor) | Choose **Build** for each part, not only **OK** |
| "You need at least one table." (or a register, restroom, kitchen) | Drag the missing item onto the plan |
| "Too many staff." | No more than 4 people before 2 stars, 8 afterwards |
| "Tables and the register must have someone assigned to them." | Assign a waiter to every triangle in **Seating Layout** |
| "Contains characters that cannot be used." | The name may not contain a quotation mark, #, %, ;, / or a backslash |
| "Restroom, kitchen or register worn out: we cannot open." | Use **Repairs** or buy a new item |
| A setting is grey | The restaurant is open. Wait until closing time |
| No guests enter | Check the hours, the day off, the free tables, the reserved tables and the stock. Lower the prices or advertise |
| Guests leave angry | Seat waiting groups by hand, hire another waiter or cook, raise **Order qty** |
| A group cannot be seated | The table is too small or has not been cleared |
| A dish is always sold out | Raise its **Order qty** |
| No music or sound | Check that **BGM** and **Sound Effects** are ticked in **Options** |
| No new star | Read **Your Restaurant's Level** and compare with Appendix B |

---

## Appendix A: Eras

@@ERAS@@

The Future appears later (chapter 10).

## Appendix B: Conditions for each star

A dash means that there is no such condition. Where one era differs from the others, its figure is given in brackets.

**Jomon, Heian, Sengoku, Edo and Taisho**

@@RANKS@@

**Future**

@@RANKS_FUTURE@@

The averages of cook skill, waiter speed and staff morale run from 0 to 100.

## Appendix C: Building and furnishing

**Stars** is the number of stars required. Luxury, trend and comfort are figures from the game's files; the game does not
show them.

**Walls, entrances and floors**

@@PARTS@@

**Equipment**

@@EQUIPMENT@@

**Tables**

A single figure for luxury, trend or comfort applies to all sizes; four figures are given in the order of the sizes.

@@TABLES@@

**Decorations**

@@DECOR@@

## Appendix D: Waiters and cooks

The abilities run from 0 to 100 and are those at the time of hiring. The Learning value is never shown by the game.

**Waiters**

@@WAITERS@@

**Cooks**

The last two columns show a bonus or a deduction in skill for the dishes of a certain cuisine. The deductions matter only in
the Future, where the dishes of several eras can be sold.

@@COOKS@@

Each of the first five eras also offers one or two guest cooks played by a real performer. They are not listed here.

## Appendix E: Dishes

The standard cost applies before the settings of chapter 5. *Sage Sake* and *Sage Water* cost \u00a5100 in every era and take 5
minutes. Popularity and base value are figures from the game's files: a popular dish is ordered more often, and the base value
is part of the judgement of its taste. One dish of the Future is not listed.

@@DISHES@@

## Appendix F: Famous guests

@@FAMOUS@@

---

*3,000-Year Diner* was made by PSD and published in Taiwan by Waei International. All rights to the game belong to their
owners. This is an unofficial fan project and is not connected with them. A copy of the game is required.
"""
