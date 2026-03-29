---
name: printable-study-pdf
description: Use when turning study notes, grammar summaries, exercises, or tutoring materials into a printable A4 PDF, especially when the user wants the final deliverable to be only a PDF file rather than editable source files
---

# Printable Study PDF

## Overview

Generate a clean, readable A4 study handout PDF for printing. Keep the content focused on the user's requested learning point, and default to delivering only the final PDF file.

## When To Use

- The user wants study content turned into an A4 printable handout
- The task is a grammar summary, exercise sheet, revision notes, tutoring material, or school printout
- The user explicitly asks for `PDF`, `A4打印`, `打印版`, `讲义`, `试题`, or `可打印`
- The output should be easy to read on paper
- The user does not need editable source files unless they ask for them

Do not use this skill for slide decks, posters, speech handcards from a Word draft, or visual design exploration.

## Required Workflow

1. Narrow the scope to the exact learning point the user asked for. Do not expand into a full-subject survey unless requested.
2. Organize the handout for paper reading as three parts by default: grammar summary, real exam practice, and answer key.
3. Prefer real exam-style or real-source questions when the user asks for practice, and label adapted items honestly.
4. Produce the final deliverable as a PDF.
5. If an intermediate file is needed to render the PDF, treat it as temporary and do not deliver it unless the user explicitly asks for the source file too.

## Non-Negotiable Rules

- Default output: PDF only.
- Do not leave behind HTML, Markdown, DOCX, or other editable source files as part of the deliverable unless the user asks for them.
- Keep the scope tightly tied to the user's stated error or target knowledge point.
- Optimize for print readability, not flashy visual design.
- If exercises are included, separate them from the answer section clearly.
- Default section order: `1. 语法知识总结` → `2. 真题考察` → `3. 答案`.
- `真题考察` must start on a new page.
- `答案` must start on a new page.
- If some questions are adapted rather than fully original-source reproductions, say so.

## Output Structure

Use this default PDF structure:

1. Topic title
2. Part 1: `语法知识总结`
3. Part 2: `真题考察` on a fresh page
4. Part 3: `答案` on a fresh page

Within `语法知识总结`, use a compact teaching flow:

1. Core rule summary
2. High-frequency contrasts or traps
3. Short examples

Within `真题考察`, list questions only and do not mix in answers.

Within `答案`, provide the answer key and short explanations when useful.

## Triggering Phrases

Typical requests that should trigger this skill:

- `帮我整理成A4打印版讲义`
- `做成可以直接打印的PDF`
- `给孩子出一份英语专项讲义，最后只要PDF`
- `整理成语法总结，便于A4纸打印`
- `做成复习资料，打印出来就能用`

## Validation

- Confirm the final PDF file exists.
- Confirm the PDF is the main delivered artifact.
- If temporary source files were created for rendering, clean them up before finishing unless the user asked to keep them.
