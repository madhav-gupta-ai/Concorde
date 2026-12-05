# Share to Concorde on an iPhone

A web page plus an iOS Shortcut. On the phone: open a post in Instagram, tap share, choose
**Concorde**, and the notes on that post open over the app.

This is a prototype of the share flow, not an installed app. The real thing on iOS would be a native
share extension with the same steps; that needs a Mac to build. The team's build plan listed iPhone under
"Not today", so this is an extra, and it doubles as the plan's fallback page for a phone browser.

## What is real and what is not

- **Real:** the entry in the iOS share menu, the address that Instagram hands over, the removal of the
  sharer's identifiers (`igsh`, `utm_*`, `fbclid` and others), the matching on the phone.
- **Simulated:** the notes. They come from the simulated world and are tied by hand to posts of our
  own demo accounts in `extension/bindings.js`. Ratings and written notes stay in the phone's browser.
- **Where the notes come from:** the Concorde server on the same machine as the page (port 8100, or
  `?server=<address>` before the `#`). The page asks it once for the whole list of noted posts, a
  request that names no post. With no answer within two seconds it uses the list that ships with the
  extension. A page served over https cannot ask a plain-http server; then it uses the shipped list.
- **Not tested yet:** the Shortcut on a real iPhone. The page was tested in a desktop browser at phone
  size. Do the phone test before the pitch.

## How it works

`index.html` reads the post's address from the part of its own address after `#`. A browser does not
send that part to the server, so the server that hosts the page never learns which post was shared.
The page then loads the extension's own files (`extension/data/noted-posts.js`, `bindings.js`,
`src/urls.js`, `src/server.js`, `src/content.js`) and draws the same panel as the extension, resized for a thumb.

## Run it

The phone must be able to reach the page.

1. Put the laptop and the phone on the same network (the phone's hotspot works).
2. From the repo root:

   ```
   .venv/Scripts/python.exe -m http.server 5181
   ```

   Allow it through the Windows firewall for private networks if asked.
3. Find the laptop's address with `ipconfig` (the IPv4 address of the Wi-Fi adapter, for example
   `192.168.43.120`).
4. On the phone, open `http://<that address>:5181/share/` in Safari. You should see "Check a post"
   with a box to paste a link. That box is also the fallback if the Shortcut fails.

Any static host works as well (for example GitHub Pages), as long as `share/`, `extension/` and
`brand/` keep their places next to each other.

## Make the Shortcut (about five minutes, on the iPhone)

1. Open the **Shortcuts** app, tap **+**.
2. Rename it **Concorde** (tap the name at the top). Pick an icon and colour if you like.
3. Tap the **(i)** button, turn on **Show in Share Sheet**. Under "Share Sheet Types" keep only
   **URLs** and **Text**.
4. Add the action **URL Encode** and set its input to **Shortcut Input**.
5. Add the action **Text** with this content, where *URL Encoded Text* is the variable from step 4:

   ```
   http://<laptop address>:5181/share/#<URL Encoded Text>
   ```

6. Add the action **Show Web Page** and set its input to the **Text** from step 5.
7. Tap **Done**.

To put it on a teammate's iPhone, share the Shortcut as an iCloud link from the Shortcuts app.

If "Show Web Page" refuses the address, replace step 6 with **Open URLs**. The page then opens in
Safari instead of over Instagram.

## Use it

1. In Instagram, open the demo post, tap the share (paper plane) icon, then **Share to…** to get the
   iOS share menu.
2. Scroll down the list of actions and tap **Concorde**. The first time, iOS asks whether the Shortcut
   may open the page; allow it.

The Shortcut sits in the list of actions under the row of app icons. Only an installed app can appear
among the icons.

## Which posts have notes

The ones in `extension/bindings.js`. The Instagram demo post works as it is, because Instagram shares
the same address everywhere.

Facebook does not: its phone app shares a short address (`facebook.com/share/p/…`) with an id of its
own. Share the Facebook demo post once, read the key the page prints ("has no notes for this one
(facebook:…)"), and add that key to `extension/bindings.js` next to the others.

Never bind a real person's post.
