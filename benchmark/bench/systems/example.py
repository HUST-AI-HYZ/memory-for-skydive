"""Minimal local adapter. Index window titles, without reading pixels or using a model."""
import re

from ._pictures import Pictures
from .base import TextSystem


class Example(Pictures, TextSystem):
    title = 'Window title example'
    version = '1'
    embeddings = 'none'

    def __init__(self, *args):
        super().__init__(*args)
        self.project = ''
        self.entries = []

    async def take_in(self, group, batch):
        for shot in group:
            self.entries.append({'time': shot['t'], 'text': shot['title']})

    async def records(self):
        return [f"{entry['time']} {entry['text']}" for entry in self.entries]

    async def search(self, question):
        words = set(re.findall(r'\w+', question.lower()))

        def overlap(entry):
            return len(words.intersection(re.findall(r'\w+', entry['text'].lower())))

        return sorted(self.entries, key=overlap, reverse=True)

    async def versions(self):
        return {'adapter': self.version}
