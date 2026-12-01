"""Multimodal content pipelines (text, image, table)."""

from core.pipelines.text_pipeline import TextPipeline
from core.pipelines.image_pipeline import ImagePipeline
from core.pipelines.table_pipeline import TablePipeline

__all__ = ["TextPipeline", "ImagePipeline", "TablePipeline"]
