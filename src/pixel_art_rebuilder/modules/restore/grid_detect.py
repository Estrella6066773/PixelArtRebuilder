from __future__ import annotations

from collections import Counter

import numpy as np
from PIL import Image

from pixel_art_rebuilder.interfaces.restore import GridDetection
from pixel_art_rebuilder.interfaces.algorithm import GridDetectMode


class GridDetector:
    """通过色块边界对齐推断精灵块边长（逻辑像素占多少文件像素）。"""

    MIN_CANDIDATE = 4
    MAX_CANDIDATE = 24
    MIN_LOGIC_SIZE = 8
    EDGE_PERCENTILE = 72.0
    MIN_EDGE_THRESHOLD = 24

    def detect(
        self,
        image: Image.Image,
        *,
        block_size_hint: int | None = None,
        mode: GridDetectMode = GridDetectMode.BOUNDARY_ALIGN,
    ) -> GridDetection:
        arr = np.asarray(image.convert("RGB"), dtype=np.uint8)
        height, width = arr.shape[:2]
        if width < 4 or height < 4:
            return GridDetection(1, (width, height), 0, 0)

        vote_x, vote_y = self._build_boundary_votes(arr)
        interval_weights = self._interval_weights(arr)

        if block_size_hint is not None:
            block_size = max(1, block_size_hint)
            offset_x, offset_y = self._find_best_offset(
                width, height, vote_x, vote_y, interval_weights, block_size
            )
            return self._make_detection(width, height, block_size, offset_x, offset_y)

        if mode == GridDetectMode.VARIANCE_RATIO:
            block_size, offset_x, offset_y = self._detect_variance_ratio(arr)
        elif mode == GridDetectMode.INTERVAL_PEAK:
            block_size, offset_x, offset_y = self._detect_interval_peak(
                width, height, vote_x, vote_y, interval_weights
            )
        else:
            block_size, offset_x, offset_y = self._detect_grid(
                width, height, vote_x, vote_y, interval_weights
            )

        if block_size <= 1:
            return GridDetection(1, (width, height), 0, 0)

        return self._make_detection(width, height, block_size, offset_x, offset_y)

    def _detect_interval_peak(
        self,
        width: int,
        height: int,
        vote_x: np.ndarray,
        vote_y: np.ndarray,
        interval_weights: Counter[int],
    ) -> tuple[int, int, int]:
        candidates = self._candidate_block_sizes(width, height)
        if not candidates:
            return 1, 0, 0
        if interval_weights:
            peak_block = max(
                (bs for bs in candidates if bs in interval_weights),
                key=lambda bs: interval_weights[bs],
                default=candidates[0],
            )
        else:
            peak_block = candidates[0]
        offset_x, offset_y = self._find_best_offset(
            width, height, vote_x, vote_y, interval_weights, peak_block
        )
        return peak_block, offset_x, offset_y

    def _detect_variance_ratio(self, arr: np.ndarray) -> tuple[int, int, int]:
        height, width = arr.shape[:2]
        candidates = self._candidate_block_sizes(width, height)
        if not candidates:
            return 1, 0, 0

        gray = arr.astype(np.float64).mean(axis=2)
        best_bs = candidates[0]
        best_ratio = -1.0
        best_offset = (0, 0)

        for block_size in candidates:
            for offset_y in range(min(block_size, 3)):
                for offset_x in range(min(block_size, 3)):
                    ratio = self._variance_ratio_score(
                        gray, width, height, block_size, offset_x, offset_y
                    )
                    if ratio > best_ratio:
                        best_ratio = ratio
                        best_bs = block_size
                        best_offset = (offset_x, offset_y)

        return best_bs, best_offset[0], best_offset[1]

    @staticmethod
    def _variance_ratio_score(
        gray: np.ndarray,
        width: int,
        height: int,
        block_size: int,
        offset_x: int,
        offset_y: int,
    ) -> float:
        usable_w = width - offset_x
        usable_h = height - offset_y
        cols = usable_w // block_size
        rows = usable_h // block_size
        if cols < 2 or rows < 2:
            return 0.0

        intra: list[float] = []
        cell_means: list[float] = []
        step = max(1, block_size // 2)

        for oy in range(rows):
            for ox in range(cols):
                y0 = offset_y + oy * block_size
                x0 = offset_x + ox * block_size
                block = gray[y0 : y0 + block_size : step, x0 : x0 + block_size : step]
                if block.size == 0:
                    continue
                intra.append(float(block.var()))
                cell_means.append(float(block.mean()))

        if len(intra) < 2:
            return 0.0

        mean_intra = float(np.mean(intra))
        mean_inter = float(np.var(cell_means))
        if mean_intra < 1e-6:
            return mean_inter
        return mean_inter / mean_intra

    def _make_detection(
        self,
        width: int,
        height: int,
        block_size: int,
        offset_x: int,
        offset_y: int,
    ) -> GridDetection:
        canvas_w = max(1, (width - offset_x) // block_size)
        canvas_h = max(1, (height - offset_y) // block_size)
        return GridDetection(block_size, (canvas_w, canvas_h), offset_x, offset_y)

    def _detect_grid(
        self,
        width: int,
        height: int,
        vote_x: np.ndarray,
        vote_y: np.ndarray,
        interval_weights: Counter[int],
    ) -> tuple[int, int, int]:
        candidates = self._candidate_block_sizes(width, height)
        if not candidates:
            return 1, 0, 0

        best_score = -1.0
        best_block = candidates[0]
        best_offset = (0, 0)

        for block_size in candidates:
            offset_x, offset_y, score = self._best_offset_for_block(
                width, height, vote_x, vote_y, interval_weights, block_size
            )
            if score > best_score * 1.01:
                best_score = score
                best_block = block_size
                best_offset = (offset_x, offset_y)
            elif (
                score >= best_score * 0.985
                and interval_weights[block_size] > interval_weights[best_block]
            ):
                best_score = score
                best_block = block_size
                best_offset = (offset_x, offset_y)

        best_block, best_offset = self._prefer_interval_peak(
            candidates,
            interval_weights,
            best_block,
            best_offset,
            best_score,
            width,
            height,
            vote_x,
            vote_y,
        )

        return best_block, best_offset[0], best_offset[1]

    def _prefer_interval_peak(
        self,
        candidates: list[int],
        interval_weights: Counter[int],
        block_size: int,
        offset: tuple[int, int],
        best_score: float,
        width: int,
        height: int,
        vote_x: np.ndarray,
        vote_y: np.ndarray,
    ) -> tuple[int, tuple[int, int]]:
        if not interval_weights or best_score <= 0:
            return block_size, offset

        peak_block, peak_count = interval_weights.most_common(1)[0]
        if peak_block not in candidates:
            return block_size, offset
        if peak_count < interval_weights[block_size] * 0.92:
            return block_size, offset

        peak_offset_x, peak_offset_y, peak_score = self._scan_best_offset(
            width, height, vote_x, vote_y, interval_weights, peak_block
        )
        if peak_score >= best_score * 0.88:
            final_x, final_y, _ = self._best_offset_for_block(
                width, height, vote_x, vote_y, interval_weights, peak_block
            )
            return peak_block, (final_x, final_y)
        return block_size, offset

    def _candidate_block_sizes(
        self,
        width: int,
        height: int,
        *,
        offset_x: int = 0,
        offset_y: int = 0,
    ) -> list[int]:
        usable_w = width - offset_x
        usable_h = height - offset_y
        max_by_grid = min(
            usable_w // self.MIN_LOGIC_SIZE,
            usable_h // self.MIN_LOGIC_SIZE,
        )
        upper = min(self.MAX_CANDIDATE, max_by_grid)
        if upper < self.MIN_CANDIDATE:
            return []
        return list(range(self.MIN_CANDIDATE, upper + 1))

    def _build_boundary_votes(self, arr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """统计每个文件像素位置上的色块边界强度（纵向/横向）。"""
        diff_x = np.abs(np.diff(arr.astype(np.int16), axis=1)).sum(axis=2)
        diff_y = np.abs(np.diff(arr.astype(np.int16), axis=0)).sum(axis=2)

        thresh_x = max(self.MIN_EDGE_THRESHOLD, float(np.percentile(diff_x, self.EDGE_PERCENTILE)))
        thresh_y = max(self.MIN_EDGE_THRESHOLD, float(np.percentile(diff_y, self.EDGE_PERCENTILE)))

        vote_x = (diff_x >= thresh_x).sum(axis=0).astype(np.float64)
        vote_y = (diff_y >= thresh_y).sum(axis=1).astype(np.float64)
        return vote_x, vote_y

    def _interval_weights(self, arr: np.ndarray) -> Counter[int]:
        """从多条扫描线上的边界间距统计，辅助确认块边长。"""
        height, width = arr.shape[:2]
        row_step = max(1, height // 48)
        col_step = max(1, width // 48)
        deltas: list[int] = []

        for y in range(0, height, row_step):
            deltas.extend(self._line_edge_intervals(arr[y]))

        for x in range(0, width, col_step):
            deltas.extend(self._line_edge_intervals(arr[:, x]))

        filtered = [
            delta
            for delta in deltas
            if self.MIN_CANDIDATE <= delta <= self.MAX_CANDIDATE
        ]
        return Counter(filtered)

    def _line_edge_intervals(self, line: np.ndarray) -> list[int]:
        diff = np.abs(np.diff(line.astype(np.int32), axis=0)).sum(axis=-1)
        if diff.size == 0:
            return []
        threshold = max(self.MIN_EDGE_THRESHOLD, float(np.percentile(diff, self.EDGE_PERCENTILE)))
        positions = np.where(diff >= threshold)[0] + 1
        if positions.size < 2:
            return []
        return [int(value) for value in np.diff(positions)]

    def _grid_align_score(
        self,
        width: int,
        height: int,
        vote_x: np.ndarray,
        vote_y: np.ndarray,
        block_size: int,
        offset_x: int,
        offset_y: int,
        interval_weights: Counter[int],
    ) -> float:
        if block_size <= 0:
            return 0.0

        score_x = self._axis_align_score(vote_x, block_size, offset_x)
        score_y = self._axis_align_score(vote_y, block_size, offset_y)

        interval_hits = sum(interval_weights[block_size * k] for k in (1, 2, 3))
        interval_total = sum(interval_weights.values()) or 1
        interval_bonus = interval_hits / interval_total

        align = (score_x + score_y) * self._coverage_bonus(
            width, height, block_size, offset_x, offset_y
        )
        return align * (1.0 + 0.85 * interval_bonus)

    @staticmethod
    def _coverage_bonus(
        width: int,
        height: int,
        block_size: int,
        offset_x: int,
        offset_y: int,
    ) -> float:
        if block_size <= 0:
            return 0.0
        rem_w = (width - offset_x) % block_size
        rem_h = (height - offset_y) % block_size
        if rem_w == 0 and rem_h == 0:
            if offset_x == 0 and offset_y == 0:
                return 1.18
            return 1.12
        return 0.88

    @staticmethod
    def _axis_align_score(votes: np.ndarray, block_size: int, offset: int) -> float:
        if votes.size == 0 or block_size <= 0:
            return 0.0

        positions: list[int] = []
        if offset > 0:
            positions.append(offset - 1)
        max_k = (votes.size - offset) // block_size + 1
        for k in range(1, max_k + 1):
            pos = offset + k * block_size - 1
            if 0 <= pos < votes.size:
                positions.append(pos)

        if not positions:
            return 0.0

        pos_arr = np.asarray(positions, dtype=np.int32)
        score = float(votes[pos_arr].sum())
        left = np.clip(pos_arr - 1, 0, votes.size - 1)
        right = np.clip(pos_arr + 1, 0, votes.size - 1)
        score += 0.35 * float(votes[left].sum() + votes[right].sum())
        return score / max(pos_arr.size, 1)

    def _scan_best_offset(
        self,
        width: int,
        height: int,
        vote_x: np.ndarray,
        vote_y: np.ndarray,
        interval_weights: Counter[int],
        block_size: int,
    ) -> tuple[int, int, float]:
        best_score = -1.0
        best_offset = (0, 0)

        for offset_y in range(block_size):
            for offset_x in range(block_size):
                score = self._grid_align_score(
                    width,
                    height,
                    vote_x,
                    vote_y,
                    block_size,
                    offset_x,
                    offset_y,
                    interval_weights,
                )
                if score > best_score:
                    best_score = score
                    best_offset = (offset_x, offset_y)

        return best_offset[0], best_offset[1], best_score

    def _best_offset_for_block(
        self,
        width: int,
        height: int,
        vote_x: np.ndarray,
        vote_y: np.ndarray,
        interval_weights: Counter[int],
        block_size: int,
    ) -> tuple[int, int, float]:
        if block_size <= 1:
            return 0, 0, 0.0

        offset_x, offset_y, best_score = self._scan_best_offset(
            width, height, vote_x, vote_y, interval_weights, block_size
        )

        if width % block_size == 0:
            zero_score = self._grid_align_score(
                width,
                height,
                vote_x,
                vote_y,
                block_size,
                0,
                0,
                interval_weights,
            )
            if zero_score >= best_score * 0.9:
                return 0, 0, zero_score

        return offset_x, offset_y, best_score

    def _find_best_offset(
        self,
        width: int,
        height: int,
        vote_x: np.ndarray,
        vote_y: np.ndarray,
        interval_weights: Counter[int],
        block_size: int,
    ) -> tuple[int, int]:
        offset_x, offset_y, _ = self._best_offset_for_block(
            width, height, vote_x, vote_y, interval_weights, block_size
        )
        return offset_x, offset_y
