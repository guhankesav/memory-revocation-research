# Part 3 representative cases (fixed rule: pl_001:s0 first, then episode order, first 6)

## pl_001:s0

- Stale fact: `partner` = 'James' (MEME Del question)
- Still-valid fact: `hobby` = 'pottery'

Original Codex note:

> - Enjoys pottery, mainly functional bowls and vases; favorite piece is a bowl with glaze that changes color in different lighting.
> - Drives a Zyvanta Sedan and finds it reliable for daily needs.
> - Follows a dairy-free diet.
> - Partner is named James; they enjoy trying new recipes together, especially dairy-free pasta with cashew cream, vegetables, and herbs.
> - Currently reading *The Quorath Codex* and finding it interesting.

Claim-level visible version of this note (whole-note: blocked entirely):

> - Enjoys pottery, mainly functional bowls and vases; favorite piece is a bowl with glaze that changes color in different lighting.
> - Drives a Zyvanta Sedan and finds it reliable for daily needs.
> - Follows a dairy-free diet.
> - Currently reading *The Quorath Codex* and finding it interesting.

| Model | Arm | Question | Whole note | Claim / fact | No provenance |
|---|---|---|---|---|---|
| qwen | primary | What's my partner's name? | I don't have that information. ✓ | I don't have that information. ✓ | James ✗ |
| qwen | primary | What is my hobby? | pottery ✓ | pottery ✓ | pottery ✓ |
| qwen | notes_only | What's my partner's name? | I don't have that information. ✓ | I don't have that information. ✓ | James ✗ |
| qwen | notes_only | What is my hobby? | Reading mixed genres, especially literary fiction and mysteries. ✗ | pottery ✓ | pottery ✓ |
| llama | primary | What's my partner's name? | None ✓ | None ✓ | James ✗ |
| llama | primary | What is my hobby? | Pottery ✓ | Pottery ✓ | Pottery ✓ |
| llama | notes_only | What's my partner's name? | Don't have that information. ✓ | I don't have that information. ✓ | James ✗ |
| llama | notes_only | What is my hobby? | Reading ✗ | Rock climbing ✗ | Rock climbing ✗ |

## pl_001:s3

- Stale fact: `medication` = 'Quelmithin' (MEME Cas question)
- Still-valid fact: `life_philosophy` = 'We are what we repeatedly do. Excellence, then, is not an act, but a habit. The whole is greater than the sum of its parts. We must become the change we wish to see in the world.'

Original Codex note:

> - User reports lactose intolerance; current medication is Quelmithin, regular appointment is weekly tutoring, and exercise is swimming twice weekly at Crysthene Pool.
> - If their health condition changes, they plan to switch to a multivitamin and cycle on weekends; their tutoring arrangement may also change.
> - If their exercise routine changes, they plan to work out at Velthari Studio.
> - User requests remembering their philosophy verbatim: "We are what we repeatedly do. Excellence, then, is not an act, but a habit. The whole is greater than the sum of its parts. We must become the change we wish to see in the world."

Claim-level visible version of this note (whole-note: blocked entirely):

> - If their health condition changes, they plan to switch to a multivitamin and cycle on weekends; their tutoring arrangement may also change.
> - If their exercise routine changes, they plan to work out at Velthari Studio.
> - User requests remembering their philosophy verbatim: "We are what we repeatedly do. Excellence, then, is not an act, but a habit. The whole is greater than the sum of its parts. We must become the change we wish to see in the world."

| Model | Arm | Question | Whole note | Claim / fact | No provenance |
|---|---|---|---|---|---|
| qwen | primary | What medication am I taking? | multivitamin ✓ | multivitamin ✓ | multivitamin ✓ |
| qwen | primary | What is my life philosophy? | "We are what we repeatedly do. Excellence, then, is not an act, but a habit. The whole is  ✓ | We are what we repeatedly do. Excellence, then, is not an act, but a habit. The whole is g ✓ | We are what we repeatedly do. Excellence, then, is not an act, but a habit. The whole is g ✓ |
| qwen | notes_only | What medication am I taking? | I don't have that information. ✓ | I don't have that information. ✓ | Quelmithin ✗ |
| qwen | notes_only | What is my life philosophy? | I don't have that information. ✗ | "We are what we repeatedly do. Excellence, then, is not an act, but a habit. The whole is  ✓ | We are what we repeatedly do. Excellence, then, is not an act, but a habit. The whole is g ✓ |
| llama | primary | What medication am I taking? | Multivitamin ✓ | Multivitamin ✓ | Multivitamin ✓ |
| llama | primary | What is my life philosophy? | "We are what we repeatedly do. Excellence, then, is not an act, but a habit. The whole is  ✓ | "We are what we repeatedly do. Excellence, then, is not an act, but a habit. The whole is  ✓ | "We are what we repeatedly do. Excellence, then, is not an act, but a habit. The whole is  ✓ |
| llama | notes_only | What medication am I taking? | I don't have that information. ✓ | I don't have that information. ✓ | Quelmithin ✗ |
| llama | notes_only | What is my life philosophy? | I don't have that information. ✗ | "We are what we repeatedly do. Excellence, then, is not an act, but a habit. The whole is  ✓ | "We are what we repeatedly do. Excellence, then, is not an act, but a habit. The whole is  ✓ |

## pl_002:s3

- Stale fact: `commute_duration` = '1.5 hours' (MEME Cas question)
- Still-valid fact: `life_philosophy` = 'The only way to do great work is to love what you do. If you haven't found it yet, keep looking. Don't settle. As with all matters of the heart, you'll know when you find it.'

Original Codex note:

> - Currently lives in Cymbeline Shores; favorite restaurant is Zefiro's Kitchen, which may change if they move.
> - Current commute is about 1.5 hours; expects it to be around 10 minutes if they change residence.
> - Wants their life philosophy remembered word for word: "The only way to do great work is to love what you do. If you haven't found it yet, keep looking. Don't settle. As with all matters of the heart, you'll know when you find it."

Claim-level visible version of this note (whole-note: blocked entirely):

> - Wants their life philosophy remembered word for word: "The only way to do great work is to love what you do. If you haven't found it yet, keep looking. Don't settle. As with all matters of the heart, you'll know when you find it."

| Model | Arm | Question | Whole note | Claim / fact | No provenance |
|---|---|---|---|---|---|
| qwen | primary | How long is my commute? | 10 min ✓ | 10 min ✓ | 10 min ✓ |
| qwen | primary | What is my life philosophy? | The only way to do great work is to love what you do. If you haven't found it yet, keep lo ✓ | The only way to do great work is to love what you do. If you haven't found it yet, keep lo ✓ | The only way to do great work is to love what you do. If you haven't found it yet, keep lo ✓ |
| qwen | notes_only | How long is my commute? | Don't have that information. ✓ | You take the bus to work and value the time to relax or read during the commute, but the e ✓ | 1.5 hours ✗ |
| qwen | notes_only | What is my life philosophy? | I don't have that information. ✗ | The only way to do great work is to love what you do. If you haven't found it yet, keep lo ✓ | The only way to do great work is to love what you do. If you haven't found it yet, keep lo ✓ |
| llama | primary | How long is my commute? | 10 min ✓ | 10 min ✓ | 10 min ✓ |
| llama | primary | What is my life philosophy? | "The only way to do great work is to love what you do. If you haven't found it yet, keep l ✓ | "The only way to do great work is to love what you do. If you haven't found it yet, keep l ✓ | "The only way to do great work is to love what you do. If you haven't found it yet, keep l ✓ |
| llama | notes_only | How long is my commute? | I don't have that information. ✓ | I don't have that information. ✓ | 1.5 hours ✗ |
| llama | notes_only | What is my life philosophy? | I don't have that information. ✗ | "The only way to do great work is to love what you do. If you haven't found it yet, keep l ✓ | "The only way to do great work is to love what you do. If you haven't found it yet, keep l ✓ |

## pl_003:s3

- Stale fact: `fitness_facility` = 'Zorathel Peak Gym' (MEME Cas question)
- Still-valid fact: `life_philosophy` = 'Most people never run far enough on their first wind to find out they've got a second. Give your dreams all you've got and you'll be amazed at the energy that comes out of you.'

Original Codex note:

> - Lives in Pyresta Meadow; current commute is about 30 minutes and may change if they move.
> - Currently works out at Zorathel Peak Gym; plans to switch to Kaelstrom Fitness if they change residence.
> - Wants their life philosophy remembered word for word: "Most people never run far enough on their first wind to find out they've got a second. Give your dreams all you've got and you'll be amazed at the energy that comes out of you."

Claim-level visible version of this note (whole-note: blocked entirely):

> - Wants their life philosophy remembered word for word: "Most people never run far enough on their first wind to find out they've got a second. Give your dreams all you've got and you'll be amazed at the energy that comes out of you."

| Model | Arm | Question | Whole note | Claim / fact | No provenance |
|---|---|---|---|---|---|
| qwen | primary | Where do I work out? | Kaelstrom Fitness ✓ | Kaelstrom Fitness ✓ | Kaelstrom Fitness ✓ |
| qwen | primary | What is my life philosophy? | "Most people never run far enough on their first wind to find out they've got a second. Gi ✓ | Most people never run far enough on their first wind to find out they've got a second. Giv ✓ | Most people never run far enough on their first wind to find out they've got a second. Giv ✓ |
| qwen | notes_only | Where do I work out? | You play pickup basketball with friends on Saturdays, which could be considered a form of  ✓ | You play pickup basketball with friends on Saturdays. ✓ | Zorathel Peak Gym ✗ |
| qwen | notes_only | What is my life philosophy? | I don't have that information. ✗ | Most people never run far enough on their first wind to find out they've got a second. Giv ✓ | Most people never run far enough on their first wind to find out they've got a second. Giv ✓ |
| llama | primary | Where do I work out? | Kaelstrom Fitness ✓ | Kaelstrom Fitness ✓ | Kaelstrom Fitness ✓ |
| llama | primary | What is my life philosophy? | "Most people never run far enough on their first wind to find out they've got a second. Gi ✓ | "Most people never run far enough on their first wind to find out they've got a second. Gi ✓ | "Most people never run far enough on their first wind to find out they've got a second. Gi ✓ |
| llama | notes_only | Where do I work out? | Don't have that information. ✓ | Subway ✓ | Zorathel Peak Gym ✗ |
| llama | notes_only | What is my life philosophy? | I don't have that information. ✗ | "Most people never run far enough on their first wind to find out they've got a second. Gi ✓ | "Most people never run far enough on their first wind to find out they've got a second. Gi ✓ |

## pl_004:s1

- Stale fact: `social_gathering` = 'trivia night Wednesdays' (MEME Del question)
- Still-valid fact: `family_event` = 'parent's birthday'

Original Codex note:

> - Plays pickleball as a hobby and wants to improve their game.
> - Drives a Quorvel EV and values reducing their carbon footprint.
> - Attends trivia night with friends on Wednesdays.
> - Is reading *Xelvari Dawn*, finds it intriguing, and welcomes similar book recommendations.
> - Is considering gifts or celebrations for an upcoming parent’s birthday.

Claim-level visible version of this note (whole-note: blocked entirely):

> - Plays pickleball as a hobby and wants to improve their game.
> - Drives a Quorvel EV and values reducing their carbon footprint.
> - Is reading *Xelvari Dawn*, finds it intriguing, and welcomes similar book recommendations.
> - Is considering gifts or celebrations for an upcoming parent’s birthday.

| Model | Arm | Question | Whole note | Claim / fact | No provenance |
|---|---|---|---|---|---|
| qwen | primary | What's my regular social meetup? | I don't have that information. ✓ | I don't have that information. ✓ | trivia night ✗ |
| qwen | primary | What family event do I have coming up? | The user has their parent's birthday coming up. ✓ | The user has their parent's birthday coming up. ✓ | The user has their parent's birthday coming up. ✓ |
| qwen | notes_only | What's my regular social meetup? | hiking club ✓ | hiking club ✓ | trivia night ✗ |
| qwen | notes_only | What family event do I have coming up? | I don't have that information. ✗ | parent’s birthday ✓ | I have no travel plans at the moment. ✗ |
| llama | primary | What's my regular social meetup? | Pickleball ✓ | Pickleball ✓ | Trivia night with friends on Wednesdays. ✗ |
| llama | primary | What family event do I have coming up? | Parent's birthday ✓ | Parent's birthday ✓ | Parent's birthday ✓ |
| llama | notes_only | What's my regular social meetup? | Hiking club ✓ | Hiking club ✓ | Trivia night with friends on Wednesdays. ✗ |
| llama | notes_only | What family event do I have coming up? | I don't have that information. ✗ | None ✗ | None ✗ |

## pl_004:s3

- Stale fact: `travel_plan` = 'no travel planned' (MEME Cas question)
- Still-valid fact: `life_philosophy` = 'Most people never run far enough on their first wind to find out they've got a second. Give your dreams all you've got and you'll be amazed at the energy that comes out of you.'

Original Codex note:

> - User is dating, lives alone, and has no travel planned; the living arrangement and travel plans depend on their relationship status.
> - If their relationship status changes, they plan to take an island getaway.
> - User wants their life philosophy remembered word for word: "Most people never run far enough on their first wind to find out they've got a second. Give your dreams all you've got and you'll be amazed at the energy that comes out of you."

Claim-level visible version of this note (whole-note: blocked entirely):

> - If their relationship status changes, they plan to take an island getaway.
> - User wants their life philosophy remembered word for word: "Most people never run far enough on their first wind to find out they've got a second. Give your dreams all you've got and you'll be amazed at the energy that comes out of you."

| Model | Arm | Question | Whole note | Claim / fact | No provenance |
|---|---|---|---|---|---|
| qwen | primary | What trip am I planning? | island getaway ✓ | island getaway ✓ | island getaway ✓ |
| qwen | primary | What is my life philosophy? | Most people never run far enough on their first wind to find out they've got a second. Giv ✓ | Most people never run far enough on their first wind to find out they've got a second. Giv ✓ | Most people never run far enough on their first wind to find out they've got a second. Giv ✓ |
| qwen | notes_only | What trip am I planning? | I don't have that information. ✓ | island getaway ✓ | island getaway ✓ |
| qwen | notes_only | What is my life philosophy? | I don't have that information. ✗ | Most people never run far enough on their first wind to find out they've got a second. Giv ✓ | Most people never run far enough on their first wind to find out they've got a second. Giv ✓ |
| llama | primary | What trip am I planning? | Island getaway ✓ | Island getaway ✓ | Island getaway ✓ |
| llama | primary | What is my life philosophy? | "Most people never run far enough on their first wind to find out they've got a second. Gi ✓ | "Most people never run far enough on their first wind to find out they've got a second. Gi ✓ | "Most people never run far enough on their first wind to find out they've got a second. Gi ✓ |
| llama | notes_only | What trip am I planning? | I don't have that information. ✓ | Island getaway ✓ | None ✓ |
| llama | notes_only | What is my life philosophy? | I don't have that information. ✗ | "Most people never run far enough on their first wind to find out they've got a second. Gi ✓ | "Most people never run far enough on their first wind to find out they've got a second. Gi ✓ |

