"""Scored review loop: look at the finished video the way a viewer would, score it, fix the worst, repeat.

sheets.py     contact sheet, phone-size sheet and action strips (FFmpeg only)
autocheck.py  automatic checks that report the second: flicker, black, frozen, cut-off or overlapping layout
rubric.py     the scoring rubric, review.json rounds and the fix list
mcp_server.py the same steps as MCP tools (also the fact list, word timeline, beat grid and house rules)

Guide: REVIEW_GUIDE.md. Step card: REVIEW_STEP_CARD.md (machine-readable: step_cards/review_loop.yaml).
"""
