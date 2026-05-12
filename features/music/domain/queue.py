from __future__ import annotations

import random

from .state import MusicData, PlayerState


class QueueManager:
    def __init__(self, state: PlayerState):
        self.state = state

    def rebuild_queue(self, do_shuffle: bool, reset_index: bool = False):
        if not self.state.main_queue:
            return
        if do_shuffle:
            self.state.queue = random.sample(self.state.main_queue, len(self.state.main_queue))
        else:
            self.state.queue = self.state.main_queue.copy()
        if reset_index:
            self.state.current_index = 0

    def move_index(self, direction: int = 0) -> MusicData | None:
        if not self.state.queue:
            return None

        new_index = self.state.current_index + direction
        if new_index < 0:
            new_index = 0
        if new_index >= len(self.state.queue):
            if self.state.loop:
                new_index = 0
            else:
                return None

        self.state.current_index = new_index
        self.state.current_song = self.state.queue[new_index]
        return self.state.current_song

    def remaining_songs(self) -> int:
        queue_len = len(self.state.queue)
        if queue_len == 0:
            return 0

        current_index = self.state.current_index
        if current_index < 0:
            current_index = 0
        if current_index >= queue_len:
            return 0

        return queue_len - current_index - 1
