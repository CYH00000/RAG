from typing import List


class RecursiveCharacterTextSplitter:
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 150,
                 separators: List[str] = None):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = separators or ["\n\n", "\n", "。", ". ", " ", ""]

    def split(self, text: str) -> List[str]:
        return self._split_text(text, self.separators)

    def _split_text(self, text: str, separators: List[str]) -> List[str]:
        sep = separators[0]
        remaining = separators[1:]

        if not sep:
            return self._merge_splits([text])

        splits = text.split(sep)
        return self._merge_splits(splits, remaining)

    def _merge_splits(self, splits: List[str],
                      remaining_seps: List[str]) -> List[str]:
        chunks = []
        current = ""
        for split in splits:
            if len(current) + len(split) <= self.chunk_size:
                current += split
            else:
                if current:
                    chunks.append(current.strip())
                if len(split) > self.chunk_size and remaining_seps:
                    sub_chunks = self._split_text(split, remaining_seps)
                    chunks.extend(sub_chunks)
                else:
                    # Start new chunk with overlap from previous
                    current = current[-self.chunk_overlap:] if current else ""
                    current += split

        if current.strip():
            chunks.append(current.strip())

        # Merge short final chunk into previous
        if len(chunks) >= 2 and len(chunks[-1]) < 100:
            chunks[-2] = chunks[-2] + " " + chunks[-1]
            chunks.pop()

        return chunks
