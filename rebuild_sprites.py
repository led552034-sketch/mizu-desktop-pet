#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mathematical Checkerboard Invariant Extraction for Mizu Desktop Pet.
Replaces naive color thresholding with an exact analytical 30x30 checkerboard model.
Completely eliminates:
  1. Internal holes inside grey fur shadows (neck, chest, belly, paws).
  2. Trapped checkerboard squares between legs and inside curled tails.
  3. Semi-transparent fuzzy fringes and DWM alpha blending artifacts on Windows.
Standardizes all 22 sprites onto a fixed 220x170 transparent canvas with crisp binary alpha.
"""

import os
from collections import deque
import cv2
from PIL import Image
import numpy as np

IMG_PATH = "IMG_1605.JPG"
SPRITES_DIR = "assets/sprites"
SPRITES_LEFT_DIR = "assets/sprites_left"

CANVAS_W = 220
CANVAS_H = 170
GROUND_Y = 162
SCALE = 0.45

# Exact non-overlapping global coordinate bounds for all 22 sprites:
SPRITE_SPECS = [
    # Row 1 (Idle) - paws end at y=346
    ('idle_stand_1',  80, 348,   40,  420, None),
    ('idle_stand_2',  80, 348,  480,  850, None),
    ('idle_sit',      75, 348,  930, 1150, None),
    ('idle_loaf',    120, 348, 1240, 1435, None),
    ('stalk',         80, 348, 1500, 1940, None),

    # Row 2 (Walk) - row 1 ends at 348; row 2 runs 475 to 710
    ('walk_1',       475, 710,   30,  410, None),
    ('walk_2',       475, 710,  410,  790, None),
    ('walk_3',       475, 710,  800, 1175, None),
    ('walk_4',       475, 710, 1175, 1550, None),
    ('walk_5',       475, 710, 1550, 1910, {'fix_walk5_leg': True}),
    ('walk_6',       475, 710, 1925, 2340, None),

    # Row 3 (Action) - row 2 ends at 710; row 3 runs 770 to 1100
    ('stretch',      770, 1100,   50,  400, {'mask_r_end': 55, 'mask_c_end': 220}),
    ('sneak',        840, 1100,  460,  820, None),
    ('sleep',        880, 1100, 1230, 1540, None),
    ('pounce',       810, 1100, 1820, 2250, None),

    # Row 4 (Directional) - row 3 ends at 1100; row 4 runs 1200 to 1545
    ('sit_front',   1220, 1545,  120,  280, None),
    ('sit_look',    1220, 1545,  500,  690, None),
    ('stand_side',  1220, 1545,  830, 1180, None),
    ('sit_back_34', 1220, 1545, 1260, 1490, None),
    ('butt_view',   1190, 1545, 1615, 1780, None),
    ('groom_1',     1280, 1545, 1815, 2055, None),
    ('groom_2',     1280, 1545, 2085, 2355, None),
]

def fill_internal_holes(mask):
    """Fills any internal hole enclosed by foreground pixels."""
    h, w = mask.shape
    is_outer_bg = np.zeros((h, w), dtype=bool)
    q = deque()
    for y in range(h):
        for x in (0, w - 1):
            if not mask[y, x] and not is_outer_bg[y, x]:
                is_outer_bg[y, x] = True
                q.append((y, x))
    for x in range(w):
        for y in (0, h - 1):
            if not mask[y, x] and not is_outer_bg[y, x]:
                is_outer_bg[y, x] = True
                q.append((y, x))
    while q:
        cy, cx = q.popleft()
        for dy, dx in ((-1,0), (1,0), (0,-1), (0,1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w and not is_outer_bg[ny, nx] and not mask[ny, nx]:
                is_outer_bg[ny, nx] = True
                q.append((ny, nx))
    return ~is_outer_bg

def process_sprites():
    img = np.array(Image.open(IMG_PATH))
    os.makedirs(SPRITES_DIR, exist_ok=True)
    os.makedirs(SPRITES_LEFT_DIR, exist_ok=True)

    print("Extracting sprites using Mathematical Checkerboard Invariant Model...")

    for name, r0, r1, c0, c1, extra in SPRITE_SPECS:
        patch = img[r0:r1, c0:c1].copy()
        ph, pw, _ = patch.shape

        # Pre-repair artist artifacts in source image
        if extra and extra.get('fix_walk5_leg'):
            # Fill unpainted far leg in walk_5 with solid dark grey fur
            for y in range(163, 200):
                for x in range(155, 185):
                    patch[y, x] = [67, 67, 68]

        # 1. Analytical 30x30 Checkerboard Model:
        # Phase constants: py = 26, px = 0; period = 30; colors = 155 (light), 65 (dark)
        y_grid, x_grid = np.indices((ph, pw))
        global_y = y_grid + r0
        global_x = x_grid + c0
        sq = (((global_y - 26) // 30) + (global_x // 30)) % 2
        model_bg = np.where(sq == 0, 155, 65)

        # Background match condition: within tolerance of analytical model & neutral chroma
        err_to_model = np.max(np.abs(patch - model_bg[:, :, None]), axis=2)
        color_diff = np.max(patch, axis=2).astype(int) - np.min(patch, axis=2).astype(int)
        is_bg = (err_to_model < 16) & (color_diff < 16)

        # Apply specific text mask if needed (e.g. Action header)
        if extra and 'mask_r_end' in extra:
            is_bg[0:extra['mask_r_end'], 0:extra['mask_c_end']] = True

        # Pass 1: Flood-fill outer background from borders
        visited = np.zeros((ph, pw), dtype=bool)
        q = deque()
        for y in range(ph):
            for x in (0, pw - 1):
                if is_bg[y, x] and not visited[y, x]:
                    visited[y, x] = True
                    q.append((y, x))
        for x in range(pw):
            for y in (0, ph - 1):
                if is_bg[y, x] and not visited[y, x]:
                    visited[y, x] = True
                    q.append((y, x))
        while q:
            cy, cx = q.popleft()
            for dy, dx in ((-1,0), (1,0), (0,-1), (0,1)):
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < ph and 0 <= nx < pw and not visited[ny, nx] and is_bg[ny, nx]:
                    visited[ny, nx] = True
                    q.append((ny, nx))

        # Pass 2: Clean trapped background inside loops (like curled tail loop)
        # Any unvisited island that consists 100% of checkerboard model pixels is cleared:
        unvisited_chk = (~visited) & is_bg
        # Identify components of unvisited_chk
        vis_chk = np.zeros((ph, pw), dtype=bool)
        for y in range(ph):
            for x in range(pw):
                if unvisited_chk[y, x] and not vis_chk[y, x]:
                    comp = []
                    q2 = deque([(y, x)])
                    vis_chk[y, x] = True
                    while q2:
                        cy, cx = q2.popleft()
                        comp.append((cy, cx))
                        for dy, dx in ((-1,0), (1,0), (0,-1), (0,1)):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < ph and 0 <= nx < pw and not vis_chk[ny, nx] and unvisited_chk[ny, nx]:
                                vis_chk[ny, nx] = True
                                q2.append((ny, nx))
                    # If this island is larger than 15 pixels and matches checkerboard, it's trapped background!
                    if len(comp) > 15:
                        for cy, cx in comp:
                            visited[cy, cx] = True

        # Pass 3: Mathematical Checkerboard Boundary Flanking Filter
        # Eliminates the 30x30 / 60x60 grid guideline wireframe without touching the cat body.
        # Grid lines are 1-2px lines at checkerboard boundaries flanked on both sides by outer background.
        bg_padded = np.pad(visited, 2, mode='constant', constant_values=True)
        left_bg = bg_padded[2:-2, 1:-3] | bg_padded[2:-2, :-4]
        right_bg = bg_padded[2:-2, 3:-1] | bg_padded[2:-2, 4:]
        up_bg = bg_padded[1:-3, 2:-2] | bg_padded[:-4, 2:-2]
        down_bg = bg_padded[3:-1, 2:-2] | bg_padded[4:, 2:-2]
        flanked = (left_bg & right_bg) | (up_bg & down_bg)

        dist_x = np.minimum(global_x % 30, 30 - (global_x % 30))
        dist_y = np.minimum((global_y - 26) % 30, 30 - ((global_y - 26) % 30))
        on_boundary = (dist_x <= 1) | (dist_y <= 1)

        patch_mean = np.mean(patch, axis=2)
        grid_lines = (~visited) & flanked & on_boundary & (color_diff < 16) & (patch_mean >= 45) & (patch_mean <= 175)
        cat_mask = (~visited) & (~grid_lines)

        # Pass 4: Solidify cat body (fill any tiny 1-2 pixel pinholes in body fur)
        # We only fill small interior pinholes (size < 15 pixels) so natural leg gaps are preserved
        cat_mask_filled = fill_internal_holes(cat_mask)
        diff_holes = cat_mask_filled & (~cat_mask)
        vis_hole = np.zeros((ph, pw), dtype=bool)
        for y in range(ph):
            for x in range(pw):
                if diff_holes[y, x] and not vis_hole[y, x]:
                    comp = []
                    q3 = deque([(y, x)])
                    vis_hole[y, x] = True
                    while q3:
                        cy, cx = q3.popleft()
                        comp.append((cy, cx))
                        for dy, dx in ((-1,0), (1,0), (0,-1), (0,1)):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < ph and 0 <= nx < pw and not vis_hole[ny, nx] and diff_holes[ny, nx]:
                                vis_hole[ny, nx] = True
                                q3.append((ny, nx))
                    # Small pinholes are filled, large gaps (like under belly) are left open:
                    if len(comp) < 15:
                        for cy, cx in comp:
                            cat_mask[cy, cx] = True

        # Pass 5: Connected Component Isolation
        # Retain strictly the main cat component, discarding any disconnected line fragments or specks
        num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(cat_mask.astype(np.uint8), connectivity=8)
        areas = [stats[i, 4] for i in range(1, num_labels)]
        main_label = np.argmax(areas) + 1
        cat_clean = (labels == main_label)

        # Create RGBA
        alpha = np.where(cat_clean, 255, 0).astype(np.uint8)
        rgba = np.dstack([patch, alpha])

        # Auto-trim to actual non-transparent bounding box
        y_idx, x_idx = np.where(alpha > 0)
        if len(y_idx) == 0:
            print(f"Warning: No pixels found for {name}!")
            continue

        min_y, max_y = y_idx.min(), y_idx.max()
        min_x, max_x = x_idx.min(), x_idx.max()
        trimmed = rgba[min_y:max_y+1, min_x:max_x+1]
        im_trimmed = Image.fromarray(trimmed)

        # Scale down uniformly
        new_w = int(im_trimmed.width * SCALE)
        new_h = int(im_trimmed.height * SCALE)
        scaled = im_trimmed.resize((new_w, new_h), Image.Resampling.LANCZOS)

        # Binary alpha quantization: crisp 0 or 255 (eliminates semi-transparent fringes on Windows)
        scaled_arr = np.array(scaled)
        crisp_alpha = np.where(scaled_arr[:, :, 3] >= 110, 255, 0).astype(np.uint8)
        scaled_crisp = Image.fromarray(np.dstack([scaled_arr[:, :, :3], crisp_alpha]))

        # Place onto fixed 220x170 transparent canvas
        canvas = Image.new('RGBA', (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        pos_y = GROUND_Y - new_h
        pos_x = (CANVAS_W - new_w) // 2
        canvas.paste(scaled_crisp, (pos_x, pos_y), scaled_crisp)

        # Save right facing
        right_path = os.path.join(SPRITES_DIR, f"{name}.png")
        canvas.save(right_path)

        # Save left facing (flipped)
        canvas_left = canvas.transpose(Image.FLIP_LEFT_RIGHT)
        left_path = os.path.join(SPRITES_LEFT_DIR, f"{name}.png")
        canvas_left.save(left_path)

        print(f"  [OK] {name:14s}: orig={im_trimmed.width:3d}x{im_trimmed.height:3d} -> scaled={new_w:3d}x{new_h:3d} at ({pos_x:2d}, {pos_y:2d})")

    print("\nAll 22 sprites extracted with Mathematical Invariant Model and Binary Alpha!")

if __name__ == "__main__":
    process_sprites()
