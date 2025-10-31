from dataclasses import dataclass, replace
from typing import Optional
from datetime import datetime


@dataclass(frozen=True)
class Batch:
    """バッチの状態を表すドメインオブジェクト"""
    id: int
    batch_name: str
    is_running: bool
    total_count: int
    processed_count: int
    last_started_at: Optional[datetime]
    last_finished_at: Optional[datetime]
    updated_at: Optional[datetime]

    # ---- 派生プロパティ ----
    @property
    def progress_percent(self) -> float:
        """進捗率を算出"""
        if self.total_count == 0:
            return 0.0
        return round(self.processed_count * 100.0 / self.total_count, 2)

    # ---- 状態変更メソッド ----
    def started(self) -> "Batch":
        """バッチ開始状態に変更"""
        return replace(
            self,
            is_running=True,
            last_started_at=datetime.now(),
        )

    def finished(self) -> "Batch":
        """バッチ完了状態に変更"""
        return replace(
            self,
            is_running=False,
            last_finished_at=datetime.now(),
        )

    def update_progress(self, processed_count: int) -> "Batch":
        """処理件数を更新した新しい Batch を返す"""
        return replace(
            self,
            processed_count=processed_count,
            updated_at=datetime.now(),
        )

    def add_progress(self) -> "Batch":
        """処理数を加算する"""
        return replace(
            self,
            processed_count=self.processed_count + 1,
            updated_at=datetime.now(),
        )