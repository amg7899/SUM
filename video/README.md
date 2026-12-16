# ECOES advertising videos (work in progress, not part of the site)

Handoff from the session of 2026-12-15, written for the next Claude session. This folder lives only on the branches `claude/gracious-hamilton-1q5sbp` (first session) and `claude/sleepy-davinci-wwhctl` (from the second session on, the newer state). Never merge it into `claude/website-build-files-m52uk7`: GitHub Pages publishes that branch as it is (`.nojekyll`), so the folder would go live.

## Goal (client)
Two finished clips, 20–30 s each, 16:9:
1. **ECOES MultiCharger Mobile** "in the middle of nowhere": a lay-by beside a desert highway at blue hour (the frames below).
2. **ECOES MultiCharger Box** in front of a hotel or restaurant.

**ECOES Mobile dropped (client, 2026-12-16):** it goes from the site, the brochures and everywhere else. Still two videos of about 30 s: the hotel one (Box, in progress) and one "in the middle of nowhere, as we started" (the desert lay-by of the Mobile frames). Which product it shows is settled with the client when we get there; the Box is the one left. Order agreed: finish the hotel video to an OK point, then the site changes (the client has requests and details for them), then the second video.

The story is the same in both. The Mobile or Box arrives and is set up. An electric car arrives, the driver plugs in, pays and drives away.

The client's rule: **do not move to the next part until the current part is right.**

## Product truth (the client checks this; pre-orders and the EUIPO design depend on it)
- **Charging cells:** two cells in the left half of the box (on the Mobile, the half next to the drawbar), each with a black DC charger with a blue ring. **3 cables in all** (client, 2026-12-16; it was 4): one charger has one cable, the other two. We drew the left charger with one cable and the right with two; the client may want it the other way. The Mobile frames still show 4 cables (the Mobile is dropped, see Goal).
- **Nothing opens:** no doors, no hatches, no flaps.
- **Cables never touch or drag on the ground.** They hang in short loops under each charger, and each plug sits in a grey holder beside the niche frame, as in `Mobile-Part-1-frame-2.jpg`.
- **Body:** a red ribbed box with a silver aluminium frame, white lettering "ECOES MultiCharger" and two axles.
- **Sound:** no engine sound, not even the pickup's, and no generator sound. Only tyres on gravel and a light wind. The generated clips carry no music, voices, on-screen text or subtitles; music and the end card are added in the edit.

## What went wrong so far
The client's take in the Gemini app used only the start frame. It invented a different trailer, smaller and with the lettering on the right, whose front door opened at about 4.5 s. The motion was rushed and choppy: the pickup crossed half the frame in 1.5 s, then jumped. The cables ended on the gravel. Arrival, getting out and plugging in were all crammed into 10 s.

## New direction from the client (2026-12-15, later message; replaces the 8 s parts)
- **One prompt per clip.** Each whole clip comes from one prompt plus a few concept photos, never many separate tasks (the client thinks they cost more). Both clips must be professional, natural and slow, with nothing random, funny or distorted. Light information captions are allowed where they help.
- **Length:** we told the client 20 s is too short at a slow pace, so each clip is about 30 s. The Mobile clip may be a little longer.
- **Mobile story:** the pickup arrives with the cables stowed. A customer arrives by car, gets out and plugs in. Then a change of view (POV) shows him paying by phone, and he drives away.
- **Box story:** a truck brings the Box and sets it down at a spot in front of a hotel or restaurant. A customer charges. Then comes a second part: the hotel's power goes out, the Box takes over at once and the lights come back.
  - The client wrote "самосвал" (dump truck). We chose a truck with a loader crane lifting the Box by its roof eyes, because tipping it out would be the bumping the client does not want. The client may correct this.
  - In our Box version the driver leaves the car charging and walks to the restaurant. The blackout happens then.
- **Model for this:** Gemini Omni 1.2 Flash (`gemini-omni-1.2-flash`, Interactions API, `POST /v1beta/interactions`). It takes several reference images, makes several shots in one clip and generates up to 15 s at a time. A 30 s clip is two 15 s runs of the same prompt, joined in the edit; the client gets one finished video. Cost is per second, so 2 × 15 s costs the same as 30 s. Captions go on in the edit (ffmpeg), not in the prompt, because generated text comes out garbled; their wording goes to the client for approval.
- **Billing:** the project (number 592934678516) has no billing. The client enabled the Agent Platform API on 2026-12-15, but Vertex then answers "This API method requires billing to be enabled". Omni has no free tier. The client must enable billing (https://console.developers.google.com/billing/enable?project=592934678516) before any paid run.
- **Box package (sent 2026-12-15):** `box/BOX-Snimka-1.jpg` (the empty hotel car park, unchanged), `box/BOX-Snimka-2.jpg` (the truck with the Box, the cables retouched into loops with plugs in grey holders) and `box/BOX-Snimka-3.jpg` (the Box standing on the ground in front of the hotel, a composite of the Box from Snimka-2 onto the empty plate, with the hidden lower part rebuilt, a contact shadow and a faint wet reflection). The prompt is in `box/BOX-prompt.txt` (6 shots, 30 s). Scripts are in `tools/box/`: `clean3.py` removes the old cables, `draw.py` draws loops, plugs and holders at 0.72× the Mobile geometry, `ground.py` builds Snimka-3. They write to the old scratchpad path, so adapt it.
- Price we quoted (secondary sources): Omni 1.2 Flash about 0.10 USD/s at 1080p (0.07 at 720p), so about 3 USD per 30 s clip.
- **Budget (client, 2026-12-15, after that quote):** quality first. The client wrote "направи ги 5/10" (we read it as 5–10 USD per video) and said up to 50 USD in total for both videos is fine. Plan sent to the client:
  - An A/B test of Box shot 1 (4 s) on Veo 3.1 (quality tier, Vertex, from the exact frame) and on Omni 1.2 (about 2 USD), then the better model for everything.
  - Two variants of every part; we pick the best and check it frame by frame.
  - Full HD 1080p. Sound, music, captions and the end card go on in the edit.
  - Estimate: Box 12–15 USD, Mobile 12–15 USD, plus about 10 USD reserve for fixes, so at most about 40 USD.
  - Veo without generated audio (about 0.20 USD/s) keeps this in budget; with audio (0.40) it would not.
  - Still open: does Vertex Veo accept the AQ. key once billing is on? If not, use Omni.
- **Billing, 2026-12-15:** the client reached Google Cloud's free-trial sign-up (300 USD credit for 90 days; no charge unless they activate a full pay-as-you-go account). They read the 300 USD as a cost; we explained it is free credit. It is not yet known whether trial credit covers Veo on Vertex or Omni on the Gemini API. Once the client says it is done, check for free: Vertex `countTokens` with the key answered "requires billing" before and should answer 200 once billing is linked to project 592934678516. If Google demands a full account for video, the client pays only what is used (at most 50 USD as agreed).
- Free-trial sign-up, first try: the card was declined with "card couldn't be verified" [OR_MIVEM_04]. We advised: allow online and international payments in the bank app, approve the bank's confirmation, and retry. Otherwise use another card (not prepaid or virtual; ideally the company's own card, as the payments profile is an organisation) or call the bank. Last resort: Google Cloud Billing Support.
- Billing done by the client on 2026-12-16 (free-trial account, 300 USD welcome credit).
- **Checked 2026-12-16 (third session):**
  - **Vertex (Veo):** billing is linked (no more "requires billing"), but the AQ. key is restricted to the Gemini API: every Vertex call answers 403 `API_KEY_SERVICE_BLOCKED`. Fix, asked of the client on 2026-12-16: https://console.cloud.google.com/apis/credentials?project=592934678516 → the key → API restrictions → also tick "Vertex AI API" (now shown as "Agent Platform API") → Save. The key ("Gemini API Key") is bound to its AI Studio service account (`ais-gemini-key-fe91…@592934678516.iam.gserviceaccount.com`), so it acts with that account's IAM rights: the account also needs the role Vertex AI User (IAM → Grant access); asked of the client together with the restriction. `tools/gen.py probe` checks it for free: 400 means the key reaches Vertex; 403 with a permission message means the role is missing. Vertex is billed to the Cloud billing account, so the welcome credit should pay for Veo (not confirmed).
  - **Gemini API (Omni) needs AI Studio Prepay credits,** bought in AI Studio (aistudio.google.com/projects, 5–10 USD minimum, non-refundable, 12 months); the Cloud welcome credit does not cover the Gemini API. The first paid Omni request (Box shot 1, 6 s, 1080p) answered HTTP 402 "Your prepayment credits are depleted"; nothing was charged. Omni is the fallback if Vertex refuses the key.
  - **Omni 1.2 Flash in detail** (Google's cookbook, google-gemini/cookbook `quickstarts/Get_started_Omni.ipynb`; ai.google.dev is blocked here): duration "3s"–"15s" (default 10s); **start and end frame work** (keyframe interpolation, 3–10 s: two images and "Use the first image as the starting frame and the second image as the ending frame"); up to 6 reference images; the mode comes from the wording (`generation_config.video_config.task` only as a fallback, it adds limits); no negative-prompt or audio-off field, say it in the prompt; the video is in `steps[]` (`model_output`, content `video`), with `delivery: uri` downloaded from `v1beta/files/{name}:download?alt=media`. Price (secondary sources): 0.07 USD/s at 720p, about 0.104 at 1080p (upsampled from 720p), 0.209 at 4K.
  - **`tools/gen.py`** runs one part either way (`veo` or `omni` START END PROMPT OUT, `--seconds`, `--seed`); Veo without audio, 1080p, with a negative prompt.
  - **Box shot 1:** in `BOX-Snimka-2.jpg` the truck faces left (cab on the left), so it arrives from the right, cab first (`BOX-prompt.txt` said "from the left"; fixed). Prompt: `box/BOX-shot1-prompt.txt` (gen.py adds the start/end line for Omni). The truck in Snimka-2 shows no crane, so shot 2 (the crane lowers the Box) needs a frame with the crane or another way to unload.
- **Vertex is blocked by an organisation policy (2026-12-16):** saving the key with Agent Platform API added failed: "Operation denied by org policy: constraints/iam.managed.disableServiceAccountApiKeyCreation … unless the API Key's API targets are non-empty and exclusively limited to the allowedServices". The project sits in a Google Cloud organisation whose default policy allows service-account-bound keys only for the Gemini API. Nothing changed on the key. Changing that policy needs the Organization Policy Administrator role at organisation level: too many steps for the client, so we dropped Veo.
- **Decision (2026-12-16): Omni 1.2 Flash with AI Studio Prepay credits.** The client buys credits in AI Studio (10 USD suggested: the test and the whole Box clip; about 0.104 USD/s at 1080p). Every Gemini API call answers 402 until then, even a one-token text request, so a background check (gemini-2.5-flash-lite, one output token, about 0.000001 USD once credited) shows when the credit is in. The client approved the Box shot 1 test ("ти почваш"): `gen.py omni box/BOX-Snimka-1.jpg box/BOX-Snimka-2.jpg box/BOX-shot1-prompt.txt …`, 6 s, 1080p, about 0.65 USD.
- **The client runs the generation themselves (2026-12-16):** they declined the AI Studio credits and work in Google Cloud's own studio (Agent Platform, formerly Vertex AI; billed to the free-trial credit) with Veo 3.1. We send the photos, the prompt and the steps, one part at a time (layout under "Working with the client"). Studio link (from Google's docs, docs.cloud.google.com, now allowed in the environment): https://console.cloud.google.com/agent-platform/studio/media/video?project=592934678516 → Video → Task: Image-to-video → Model: Veo 3.1 → Input images: Start / End → Prompt → Parameters (16:9, number of results 1–4, video length; output directory optional) → Run. Box shot 1 sent: Snimka-1 as Start, Snimka-2 as End, `box/BOX-shot1-prompt.txt` (start/end-frame wording), 6 s, 2 results, audio off, about 2.40 USD of credit.
- **Studio banner (2026-12-16):** "Cost-free trial welcome credit no longer applies to Gemini platform usage. Upgrade to a paid billing account to continue using Gemini platform." So Veo in the studio needs the billing account upgraded to paid (pay as you go, real money; about 0.20 USD/s for Veo 3.1 without audio). The studio defaults to Veo 3.1 Lite: switch to Veo 3.1. A second banner asks to Enable APIs.
- **Box shot 1, first take (2026-12-16):** the client generated it in the studio (2 results, 6 s, 1080p, no audio; the saved page showed Veo 3.1 Lite as the model) and liked it: the truck enters from the right at 0.5 s and stops at about 3.5 s. Wanted: the guests should move, and 3 cables. Frames redone: `box/BOX-Snimka-2.jpg` now has 3 cables and no guests at the entrance (they walk away and out of view in the clip; filled by `tools/box/people3.py`, a region-aware smooth fill, after patch copying left blocks), `box/BOX-Snimka-3.jpg` has 3 cables (`draw3.py` → `ground3.py`, after `clean3.py`). Prompt updated (3 cables, guests walking away). Next take on Veo 3.1, not Lite. Charges accrue per Run, not when saving; Google bills the card monthly.
- **Box shot 1, second take (2026-12-16, final):** the client ran it with 4 results and Generate audio on (both by mistake), so it cost up to about 9.60 USD (4 × 6 s × 0.40 USD/s, Veo 3.1 with audio) instead of 2.40; our edit drops the audio. All four: 6 s, 1080p, 24 fps; the truck enters from the right at 0.5 s and eases to a stop at about 3.7 s; 3 cables (left 1, right 2) and the lettering hold in every frame; the wheels turn; no background flicker. The guests: in `download.mp4` and `download_3.mp4` they turn translucent and vanish in the porch (about 4.2–4.7 s), rejected; in `download_2.mp4` two of them walk left behind the truck's rear, with some ghosting at the edge (5.1–5.4 s); in `download_1.mp4` one walks left behind the truck's rear (slight ghosting 5.1–5.3 s) and the small figure by the truck's rear stays, as in the end frame. Chosen: `download_1.mp4`, kept as `box/clips/BOX-shot1.mp4` (as delivered, audio included). Shot 2 starts from this clip's last frame, so the cut matches.
- **Client's rules from 2026-12-16 (later):** the shot 1 rerun is the LAST correction; every further prompt and photo must give the final result at the first run (2 results per run are the only safety). Every photo from now on has 3 cables. We assemble the clips (ffmpeg: captions, music, end card). Box = 6 clips of 4–8 s (arrive, crane unloads, EV arrives, plug in, phone payment close-up, blackout and lights back), about 36 s raw cut to about 30 s; Mobile about the same. Open problem for Box shot 2: the truck in our frames has no loader crane, so unloading needs frames with a crane or another way.
- **Box shot 2 (2026-12-16): no crane.** The client: no crane lowering the Box, because how it is mobilised is the customer's decision; in the next shot it is simply on the ground. So shot 2 is a time cut: the Box stands on its spot and the empty truck drives off to the left. Frames `box/BOX-Klip2-Snimka-1.jpg` (start) and `box/BOX-Klip2-Snimka-2.jpg` (end, also the start of shot 3), 1672×941, from `tools/box/shot2.py`: the plate of Snimka-3 (the Box on the ground) with the guests at the entrance replaced by Snimka-2's fill (the rest of the porch stays as in Snimka-1: Snimka-2's porch was re-rendered beside the truck and would leave a seam above the Box); the truck cut from Snimka-2 along an outline traced on 4x zooms, its Box removed, moved 510 px left (its rear 51 px ahead of the Box), with the red cast off the drop-side rail, the far rail drawn, the parking line seen under the chassis removed and the headlight pool and contact shadows carried along (low-passed difference to the plate). Prompt `box/BOX-shot2-prompt.txt`, 6 s, 2 results, no audio, about 2.40 USD. Shot 1's last frame matches Snimka-2 in tone (mean colour within 2 levels, slightly more contrast); in the edit, a dissolve of about 0.5 s between shots 1 and 2 marks the time cut. Box clips now: arrive, Box on the ground as the truck leaves, EV arrives, plug in, phone payment close-up, blackout and lights back.
- **Old next step (Veo by API, superseded):** when the client has changed the key, run `gen.py probe`, then Box shot 1 on Veo 3.1 (`gen.py veo box/BOX-Snimka-1.jpg box/BOX-Snimka-2.jpg box/BOX-shot1-prompt.txt …`, 6 s, about 1.20 USD from the credit; the client was told the cost), check it frame by frame and send it. Mobile package (photos + prompt) not sent yet.

## Method (first plan, superseded for generation by the section above)
- **Model:** generate here with **Google Veo 3.1 through the Gemini API**, giving our own frames as the first and last frame.
- **Parts:** one action per part, 8 s each. The end frame of part N is the start frame of part N+1, so the parts join without a seam.
- **Checks:** check every result frame by frame before the client sees it: two cells, cables in loops and off the ground, nothing opens, the trailer unchanged.
- **Edit:** join the parts with ffmpeg into 25–30 s and add the end card (logo, slogan, franchise.ecoes.eu).
- **API key:** the environment variable `GEMINI_API_KEY` on the cloud environment "ECOES sites (form checks)". It is an AI Studio auth key with an `AQ.` prefix.
  - Send it in the `x-goog-api-key` header; reportedly `Authorization: Bearer` does not work with AQ. keys.
  - The session's credential form refused `x-goog-api-key` as a header, and a long session could not save the secret at all. That is why the key is an environment variable.
  - `generativelanguage.googleapis.com` is reachable from the sandbox: without a key it answers 403 PERMISSION_DENIED.
  - Never print or log the key.
  - If the variable is missing, the client did not save it yet. Ask; never look for the key elsewhere.
  - First check, free: list the models (`GET /v1beta/models`) and confirm which Veo models and parameters (image, last frame, duration, resolution, audio) are available now.
- **Checked 2026-12-15 (second session), all free calls:**
  - The key works (`GET /v1beta/models` → 200), but **no Veo model is left in the Gemini API**. Every `veo-*` name answers 404 NOT_FOUND. Search results say the Veo 3.1 preview models in the Gemini API were shut down on 2026-10-22, and Gemini Omni replaces them. ai.google.dev is blocked from the sandbox, so this comes from search results, not Google's page.
  - The key sees `gemini-omni-1.2-flash`, `gemini-omni-1.1-flash` and `gemini-omni-flash-preview` (video through the Interactions API, `POST /v1beta/interactions`). In google-genai 3.9.0 the request has `generation_config.video_config.task` (`image_to_video`, `reference_to_video`, `extend`, …) and `response_format` `{type: video, aspect_ratio 16:9, duration, resolution 360p/720p/1080p/4k}`. It has **no last-frame field**, so it cannot hold the end frame. The Gemini app also uses Omni now, and that is the route that failed (see above). Prices from secondary sources: 1.2 Flash about 0.07 USD/s at 720p, 0.10 at 1080p.
  - Veo 3.1 GA (`veo-3.1-generate-001`, `-fast-`, `-lite-`, with `lastFrame`) is on Vertex AI (`aiplatform.googleapis.com`, reachable, us-central1). The client's project (number 592934678516) answers 403: "Agent Platform API has not been used in project … or it is disabled". The client must enable it first (console → APIs → aiplatform.googleapis.com). Whether the AQ. key is then accepted on Vertex is still to be checked with a free call. Prices from secondary sources: about 0.20 USD/s without audio, 0.40 with audio; Fast about 0.10–0.15.
- **Cost:** paid per second of video, billed to the client's Google project (Default Gemini Project).
  - 2026 prices from secondary sources: Veo 3.1 about 0.40 USD/s, Veo 3.1 Fast about 0.10–0.12 USD/s. Check the current price.
  - The client can claim 10 USD a month of Google Developer Program credits ("Claim monthly credits" in AI Studio).
  - **Before every paid run, say what it will cost and wait for the client's OK. Never run paid generation without it.**
- **Fallback the client knows:** Flow (labs.google/flow), Frames to Video + Extend, with the same frames and prompt. Veo 3.1 Quality.

## Parts: Mobile
1. **The rig arrives and stops.** `Mobile-Part-1-frame-1.jpg` (empty lay-by) → `Mobile-Part-1-frame-2.jpg` (rig parked). Prompt below.
2. **An electric car arrives and stops beside the chargers.** It starts from Part 1 frame 2.
3. **The driver plugs in.** The driver gets out, pays by card at the charger, takes a plug from its holder and plugs into the car.
4. **The driver drives away.** The driver unplugs, hangs the plug back in its holder and drives away.

The end frames of parts 2–4 still have to be made with the new cable design. `old-cable-design/Mobile-EV-plugged-in.jpg` is the earlier version: its cable runs to the car correctly, but the other cables hang to the ground.

## Parts: Box
The same four parts at a hotel or restaurant car park. The truck brings the Box (the client's picture shows it on the truck bed) and parks.
- `old-cable-design/Box-empty-car-park.jpg` is the empty car park.
- `old-cable-design/Box-truck-parked.jpg` is the truck with the Box, parked.
- `old-cable-design/Box-EV-plugged-in.jpg` is the same with a silver EV plugged in.

Their cables still hang down to the asphalt. Redo them with loops and holders, as on the Mobile, before use.

## Part 1 prompt (sent to the client on 2026-12-15, verbatim)

Photorealistic video, real-time speed, smooth and continuous motion with no jumps or morphing. The camera is locked on a tripod: no zoom, no pan, no cuts. Blue-hour dusk beside a desert highway, exactly the light of the frames.

The lay-by is empty at first. A white pickup truck with its headlights on drives in slowly from the right edge of the frame, from right to left, at a steady walking pace, towing a red two-axle trailer. It rolls straight, slows down gently and stops exactly in the position of the last frame. Nobody gets out and nothing else happens.

The trailer looks exactly as in the last frame during the whole video: a red ribbed box with a silver aluminium frame, the white lettering "ECOES MultiCharger", and two black chargers with blue rings, each with two black cables hanging in short loops, their plugs held in grey holders beside the chargers. Nothing on the trailer opens: no doors, no hatches. The cables stay in their loops and never touch the ground.

Sound: only tyres rolling on gravel and a light wind. No engine or generator noise, no music, no voices, no on-screen text, no subtitles.

## Working with the client on this
- Answer in Bulgarian: short, direct, no fluff. They pay for the tokens and get angry at wasted turns. Answer exactly what they ask; give one clear path, not a menu.
- One part per message.
- If they run a prompt themselves, use this layout:
  - a short line on top;
  - each photo in its own file card, with a caption saying which photo it is and where it goes;
  - a last message with only the prompt, as plain paragraphs (no code block, no quote, no header).
  - Photo names: `…-Snimka-1` is the start, `…-Snimka-2` the end.
- Waiting on the client, unrelated to the video: the charger text and kW split for four cars, a 4th car in the photos, the Defense code. Do not invent the kW split.

## Files
- **Mobile frames:** `Mobile-Part-1-frame-1.jpg`, the empty lay-by, and `Mobile-Part-1-frame-2.jpg`, the rig parked with the cables retouched into loops and the plugs in grey holders. Both are 1920×1080 JPEG.
- **`old-cable-design/`:** the earlier frames, for reference only. Box frames are 1672×941.
- **`tools/`:** the retouch scripts behind frame 2. They ran from the old scratchpad paths and read intermediate `.npy` files that are gone, so adapt them.
  - `pm.py`: PatchMatch completion, `complete()`, which returns a tuple.
  - `h2lib.py`: harmonic (Laplace) offset fill.
  - `h1.py`: masks.
  - `h2.py`: the clean fill.
  - `h3.py`: draws the looped cables, plugs and holders.
