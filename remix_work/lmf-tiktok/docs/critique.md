# Critique log

## Round 1
| hook | read | motion | variety | brand | sync | min |
|  6   |  7   |   7    |    6    |   7   |  8   |  6  |

1. [u 0-16] Island title content invisible (alpha bug) and the Siri glow is drawn as hard nested bands -> reads as a frame border, not a glow -> fixed the alpha; glow now drawn small, blurred, scaled up, plus a crisp rim.
2. [u 177-200] 6.5 s of a static player, gap > 4 s -> the island becomes "LIVE · Festivalgelände · 200 BPM" at u 184; final ring + art punch at u 192.
3. [u 96-160] 19 s of one trick (cards slide), cards mid-move on most beats -> moves now land on the beat (start 0.45 beat early, stiffer spring), the surge phrase (u 128-144) becomes a pile that each card slams onto.
Checks failed: gap > 4 s (outro).  Verdict: ANOTHER ROUND

## Round 2
| hook | read | motion | variety | brand | sync | min |
|  7   |  8   |   7    |    8    |   8   |  8   |  7  |

1. [u 0-2] Frame 0 has no words until 0.65 s -> "Was kann ich für dich tun?" on screen from frame 0, answered by the line.
2. [u 128-144] The pile's next card peeked into the top edge and the stack depth was hidden behind the island -> incoming card starts 2200 px up; pile fans out by rotation.
3. [u 16-17] Text collapse into the island lasted 0.25 s and read as a cut -> 1.3 beats, inOut ease, field drops out of the island after.
Checks: all pass.  Verdict: ANOTHER ROUND

## Round 3
| hook | read | motion | variety | brand | sync | min |
|  8   |  8   |   8    |    8    |   8   |  9   |  8  |

Remaining: the Safari shot is sparse between 5.0 and 6.2 s (placeholder only); weather header is static apart from the kick punch; the outro lyric view reuses the karaoke wipe from Weather (different layout).
Checks: all pass (2 flashes: drop u32, raw drop u96).  Verdict: READY
