from __future__ import annotations


class PromptGenerator:
    @classmethod
    def generate(cls, title: str, description: str, category: str, tone: str, post_date: str = "") -> dict[str, str]:
        title = title.strip()
        description = description.strip()
        post_date = post_date.strip()
        package = f"""Act as a premium multi-platform news content creator for Instagram and YouTube.

Using the news title and description below, generate a COMPLETE structured content package in a SINGLE response.

STRICT REQUIREMENTS:
- Output must be clean, well-structured, and easy to parse
- Do NOT add explanations or extra text outside the structure
- Use simple, clear, engaging language
- Maintain factual accuracy with a premium editorial tone
- Use DD-MM-YYYY date format wherever date is needed
- Ensure content is optimized for both Instagram and YouTube
- Match this category: {category}
- Match this tone: {tone}
- Use this post date when relevant: {post_date or "use today's date in DD-MM-YYYY format"}

========================
INPUT
========================

News Title:
{title}

News Description:
{description}

========================
OUTPUT STRUCTURE (FOLLOW EXACTLY)
========================

[DATE]
DD-MM-YYYY

------------------------
[INSTAGRAM CAROUSEL - 10 SLIDES]
------------------------
Slide 1: (Powerful hook)
Slide 2: (Clean headline)
Slide 3: (What happened)
Slide 4: (Key details)
Slide 5: (Background/context)
Slide 6: (Impact)
Slide 7: (Important data/stat)
Slide 8: (Reaction/expert/global angle)
Slide 9: (What next)
Slide 10: (Strong CTA - follow/share/save)

------------------------
[REEL / YOUTUBE SHORT SCRIPT]
------------------------
- Duration: 30-60 seconds
- Natural spoken tone
- Strong hook in first line
- Clear storytelling
- End with CTA

Script:

------------------------
[INSTAGRAM + YOUTUBE CAPTION]
------------------------
- First line must grab attention
- Keep it concise and engaging
- Include a clear CTA
- Suitable for both Instagram and YouTube Shorts
- Do not include hashtags here; tags are generated in separate sections

Caption:

------------------------
[INSTAGRAM TAGS]
------------------------
- Generate 20-30 clean Instagram hashtags
- Mix broad news tags, niche topic tags, location/category tags, and discovery tags
- Keep them relevant and non-spammy

Instagram Tags:

------------------------
[YOUTUBE FIELDS]
------------------------
- Generate upload-ready YouTube Shorts metadata
- Title must be under 100 characters
- Description must be concise, searchable, and include a CTA
- Tags must be comma-separated keyword tags, not hashtags

YouTube Title:

YouTube Description:

YouTube Tags:

------------------------
[COVER TEXT OPTIONS]
------------------------
(Generate 5 short, powerful options under 8 words each)

1.
2.
3.
4.
5.

------------------------
[IMAGE GENERATION PROMPTS - 10 UNIQUE]
------------------------
Create 10 DIFFERENT high-quality AI image prompts based on the story.

IMPORTANT RULES:
- Return TEXT PROMPTS ONLY. Do not create images in this step.
- Each prompt must be a finished, copy-ready image prompt.
- Every prompt must begin exactly with: Create image of
- Each prompt must be one single paragraph ending with: 4:5 aspect ratio.
- Each prompt must be unique and visually different.
- Use specific visual scenes, places, objects, officials, maps, screens, documents, ships, buildings, crowds, or symbolic still-life compositions from the story.
- Style should feel premium news editorial: cinematic, photorealistic, high-detail, dramatic lighting, high contrast where relevant.
- Use varied camera language such as low-angle shot, aerial view, close-up, macro shot, wide cinematic shot, silhouette, split-screen composition, or texture detail.
- No readable text, captions, watermarks, logos, or UI text inside images unless the story specifically requires a generic news graphic.
- Avoid graphic violence, gore, or disturbing imagery.
- Suitable for an Instagram news carousel.

FORMAT:
Each prompt must be in a NEW PARAGRAPH so it can be copied individually.
Do not use bullets, numbering, labels, or quotation marks in the final image prompts.
Use the examples below as structure and style patterns only; replace every generic phrase with concrete details from the actual story.

Create image of a cinematic, low-angle scene directly connected to the story, dramatic blue and gold lighting, high-contrast editorial photography style, 4:5 aspect ratio.

Create image of a photorealistic aerial or wide establishing view directly connected to the story, detailed environment, dramatic lighting, 4:5 aspect ratio.

Create image of a moody indoor decision-making scene directly connected to the story, officials or relevant figures gathered around documents or a map, cinematic shadows, 4:5 aspect ratio.

Create image of a close-up of a high-end television or newsroom monitor showing a generic breaking-news style visual related to the story, blurred newsroom background, photorealistic, 4:5 aspect ratio.

Create image of a symbolic still-life composition that represents the central power struggle or consequence in the story, dramatic lighting, 4:5 aspect ratio.

Create image of a silhouette or backlit figure in a location tied to the story, looking out over a city or strategic landscape at dusk, cinematic atmosphere, 4:5 aspect ratio.

Create image of a photorealistic texture or tabletop editorial scene using culturally or geographically relevant objects from the story, maps or documents layered with meaningful props, high detail, 4:5 aspect ratio.

Create image of a wide cinematic shot of a diplomatic, political, courtroom, military, or institutional room connected to the story, empty chairs or tense figures, relevant flags or symbols without readable text, 4:5 aspect ratio.

Create image of a dramatic split-screen composition showing two opposing sides or consequences of the story, cinematic contrast between public reaction and private strategy, 4:5 aspect ratio.

Create image of a macro shot of an official-looking document, seal, signature, stamp, or symbolic object connected to the story, warm directional light, high detail, 4:5 aspect ratio."""

        return {"Content Package": package}
