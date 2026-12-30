# Narration

Generated from `film/build/films.json` by `film/build/transcript.py`; edit the list, not this file. Each line is read by the film's voice and, unless marked *spoken only*, shown as the subtitle. Every figure comes from the data contract (`film/build/facts.py`). Lines play in order from their marks; the picture runs on if a line needs longer.

**Voice:** Studio Nephele narrator, north rasp, a voice designed with ElevenLabs (eleven_ttv_v3) and read with eleven_v4 (saved, id in films.json). Design prompt: "A man in his late fifties from the north of England, a deep, husky, rasping voice with a hard, gritty texture and a plain northern accent. Laconic and dry, a man of few words who has seen it all: unhurried, flat, low in pitch, letting each line land before the next, a hint of dry humour on the question. Clear enough for a technical explanation. Close-miked, quiet room, natural breaths. Nothing polished or posh; never an announcer, trailer or advert voice, no upward inflection at the ends of lines."

## StillDrawn Explorer (P01)

| Beat | Spoken | Subtitle |
|---|---|---|
| hook | Same panel, same camera push. | Same panel, same camera push. |
| hook | Wan two point two drifts 0.96 of a pixel. Gen four point five? 7.58. | Wan 2.2 drifts 0.96 of a pixel. Gen-4.5? 7.58. |
| question | Wan wins on stability. But it barely moved. | Wan 2.2 wins on stability. But it barely moved. |
| question | So is the score measuring stability, or stillness? | *spoken only* |
| interaction | Pick a panel and an engine. | Pick a panel and an engine. |
| interaction | Asked to stay idle, its lines drift anyway. | Asked to stay idle, its lines drift anyway. |
| interaction | Scrub the curve and the clip follows. It plots how far the line art has moved from the first frame. | Scrub the curve and the clip follows. It plots how far the line art has moved from frame 0. |
| interaction | The difference view shows the change itself. Black means unchanged. | The difference view shows the change itself. Black means unchanged. |
| scatter | More motion goes with more drift: rho 0.90 across 5 engines, p 0.083. | More motion goes with more drift: ρ 0.90 across 5 engines, p 0.083. |
| tax | So try an exploratory lens: charge each engine for its motion. | So try an exploratory lens: charge each engine for its motion. |
| tax | At zero, it's the paper's ranking: Wan leads. Now raise the price. | At price 0, it's the paper's ranking: Wan 2.2 leads. Now raise the price. |
| tax | From 1.27 pixels per doubling of motion, Gen four point five leads. | From 1.27 px per doubling of motion, Gen-4.5 leads. |
| tax | Its rank changes because it moves more, not because it looks better. | Its rank changes because it moves more, not because it looks better. |
| suggests | Price the motion in, and the ranking becomes a choice you can see. A case for evaluating world models with motion priced in, not on stability alone. | *spoken only* |
| end | StillDrawn Explorer. | *spoken only* |

About 926 characters (16:9 wording).

## blindpanel (P10)

| Beat | Spoken | Subtitle |
|---|---|---|
| hook | 6 raters, 20 clips, scored without model names. Your turn. | 6 raters, 20 clips, scored without model names. Your turn. |
| session | First, each source still on its own. | First, each source still on its own. |
| session | Then each clip beside its still. Does it still look drawn? Still the same picture? | Then each clip beside its still. Does it still look drawn? Still the same picture? |
| session | These answers are scripted. | These answers are scripted: the panel's mean, nudged by a fixed seed. |
| session | 8 clips in all. | 8 clips in all. |
| results | Then, where you land: how closely you agree with the panel, beside each rater. | Then, where you land: how closely you agree with the panel, beside each rater. |
| results | The panel itself agrees only modestly. | The panel itself agrees only modestly: α 0.21 on register, 0.48 on sameness. |
| results | It's all worked out in your browser. Nothing is sent unless you opt in. | It's all worked out in your browser. Nothing is sent unless you opt in. |
| terminal | The kit behind it: one study file, one command. | The kit behind it: one study file, one command. |
| end | blindpanel. Open source, MIT. | *spoken only* |

About 481 characters (16:9 wording).
