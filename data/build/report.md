# Build report

Written by `make report`. Lyric lines are not quoted beyond the most shared phrases.

| | Now | Last build |
|---|---|---|
| songs with lines | 8430 | 8430 |
| lines | 246286 | 246286 |
| ranked songs | 7963 | 7963 |
| songs that are versions of another | 203 | 203 |
| lines no other song shares, % | 56.1 | 56.1 |
| similarity threshold, harrier-oss-v1-270m | 0.91 | 0.91 |
| similarity threshold, all-MiniLM-L6-v2 | 0.695 | 0.695 |
| rank correlation of the two measures | 0.76 | 0.76 |

## How stable are the scores?

| Test | Shared lines (`commonness`) | Stock phrases (`stock_phrase_score`) |
|---|---|---|
| same ranking from both models (rank correlation) | 0.93 | 0.85 |
| songs in both models' top 50 | 25 | 26 |
| half a song against its other half (reliability) | 0.84 | 0.74 |
| different winners in 200 resamples, per model | 42 and 43 | 46 and 39 |

## Against the judged pairs

| | |
|---|---|
| Song pairs agreeing with shared lines | 22 of 30 |
| Song pairs agreeing with stock phrases | 18 of 30 |
| Line pairs above the threshold judged similar | 77% |
| Judged similar pairs that are above the threshold | 81% |

## Shared lines: the top 25

| Rank | Range | Song | Credit | Year |
|---|---|---|---|---|
| 1 | 1 to 40 | Rescue Me | Fontella Bass | 1965 |
| 2 | 1 to 44 | Please Don't Go Girl | New Kids on the Block | 1988 |
| 3 | 1 to 102 | Please Don't Go | KC And The Sunshine Band | 1979 |
| 4 | 2 to 172 | In The Still Of The Nite (From "The Jacksons") | Boyz II Men | 1992 |
| 5 | 1 to 359 | Pretty Little Angel Eyes | Curtis Lee | 1961 |
| 6 | 3 to 163 | You've Really Got A Hold On Me | The Miracles | 1962 |
| 7 | 5 to 126 | You Are | Lionel Richie | 1983 |
| 8 | 2 to 354 | Tonight My Love, Tonight | Paul Anka | 1961 |
| 9 | 2 to 292 | Eight Days A Week | The Beatles | 1965 |
| 10 | 5 to 128 | Never Gonna Let You Down | Surface | 1991 |
| 11 | 4 to 434 | Love Is All We Need | Tommy Edwards | 1958 |
| 12 | 4 to 233 | Run, Baby Run (Back Into My Arms) | The Newbeats | 1965 |
| 13 | 3 to 324 | Tell Me Why | The Belmonts | 1961 |
| 14 | 1 to 757 | When | Kalin Twins | 1958 |
| 15 | 2 to 498 | Don't You Know | Della Reese | 1959 |
| 16 | 2 to 620 | Why | Frankie Avalon | 1959 |
| 17 | 14 to 174 | Tell Me What You Want Me To Do | Tevin Campbell | 1991 |
| 18 | 9 to 311 | Ballerina Girl | Lionel Richie | 1986 |
| 19 | 9 to 343 | One More Try | Timmy T. | 1990 |
| 20 | 4 to 540 | Now And Then | The Beatles | 2023 |
| 21 | 11 to 369 | I Got A Feeling | Ricky Nelson | 1958 |
| 22 | 14 to 190 | Let Me Be The One | Expose | 1987 |
| 23 | 9 to 215 | Anytime You Need A Friend | Mariah Carey | 1994 |
| 24 | 12 to 214 | Kiss You All Over | Exile | 1978 |
| 25 | 9 to 360 | Sending All My Love | Linear | 1990 |

## Stock phrases: the top 25

| Rank | Range | Song | Credit | Year |
|---|---|---|---|---|
| 1 | 1 to 148 | Tonight My Love, Tonight | Paul Anka | 1961 |
| 2 | 3 to 57 | Rescue Me | Fontella Bass | 1965 |
| 3 | 1 to 215 | D'yer Mak'er | Led Zeppelin | 1973 |
| 4 | 2 to 368 | I'm Crying | The Animals | 1964 |
| 5 | 1 to 144 | Pretty Little Angel Eyes | Curtis Lee | 1961 |
| 6 | 1 to 195 | Love Is All We Need | Tommy Edwards | 1958 |
| 7 | 2 to 257 | One More Try | Timmy T. | 1990 |
| 8 | 2 to 318 | Oh! Darling | Robin Gibb | 1978 |
| 9 | 4 to 132 | Please Don't Go Girl | New Kids on the Block | 1988 |
| 10 | 4 to 238 | Please Don't Go | KC And The Sunshine Band | 1979 |
| 11 | 3 to 485 | That's The Way (I Like It) | KC And The Sunshine Band | 1975 |
| 12 | 4 to 234 | Give It Up Or Turnit A Loose | James Brown | 1969 |
| 13 | 2 to 561 | Close Your Eyes | Peaches & Herb | 1967 |
| 14 | 7 to 190 | Never Gonna Let You Down | Surface | 1991 |
| 15 | 1 to 485 | Goodbye Baby | Jack Scott | 1958 |
| 16 | 2 to 911 | When | Kalin Twins | 1958 |
| 17 | 18 to 166 | Kiss You All Over | Exile | 1978 |
| 18 | 5 to 298 | Love You So | Ron Holden with The Thunderbirds | 1960 |
| 19 | 1 to 1015 | My Boy Lollipop | Millie Small | 1964 |
| 20 | 9 to 382 | You Are My Lady | Freddie Jackson | 1985 |
| 21 | 11 to 317 | Run, Baby Run (Back Into My Arms) | The Newbeats | 1965 |
| 22 | 6 to 400 | Dum Dum | Brenda Lee | 1961 |
| 23 | 13 to 273 | Emotions | Mariah Carey | 1991 |
| 24 | 4 to 558 | Please Don't Go | K.W.S. | 1992 |
| 25 | 6 to 479 | Don't Leave Me This Way | Thelma Houston | 1976 |

## The most shared phrases

| Songs | Phrase |
|---|---|
| 448 | I love you |
| 223 | I need you |
| 173 | Don't let me down |
| 159 | I look in your eyes |
| 147 | Come on, baby |
| 142 | I'll never let you go |
| 135 | You and me |
| 128 | I want to be with you |
| 125 | I want your love |
| 125 | Let me tell you |
| 118 | Come on now |
| 116 | Hold me tight |
| 107 | In my heart |
| 107 | Baby, I love you |
| 105 | What am I gonna do? |
| 100 | I want you to know |
| 96 | You make me feel so good |
| 94 | Through the night |
| 90 | And I know |
| 85 | I can't let go |
| 82 | One more time |
| 81 | Take my hand |
| 81 | Here we go |
| 80 | You're all I need |
| 80 | I'll be there for you |
| 79 | Do what you wanna do |
| 79 | It's been so long |
| 76 | You know what I mean |
| 75 | I don't know |
| 73 | I can't take it no more |
| 73 | I miss you |
| 72 | Don't you know |
| 72 | No need to worry |
| 71 | Since you've been gone |
| 71 | Let me hold you |
| 70 | I can't live without you |
| 70 | I'll give you everything |
| 69 | I'm in love |
| 67 | Put your hands in the air |
| 67 | Oh yes, I do |
