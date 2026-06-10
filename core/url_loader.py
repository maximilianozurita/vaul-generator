"""
core/url_loader.py — Extracts content from YouTube URLs.

Returns a formatted string prefixed with /investigar, ready to pass
directly to ClassifyService.classify().
"""

import re

import httpx
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import NoTranscriptFound, TranscriptsDisabled

_MAX_CONTENT_CHARS = 8000
_LANG_PRIORITY = ["es", "es-419", "en"]

_VIDEO_ID_RE = re.compile(
	r"(?:youtube\.com/watch\?[^#]*v=|youtu\.be/|youtube\.com/shorts/)([a-zA-Z0-9_-]{11})"
)


class URLLoaderService:
	def load(self, url: str) -> str:
		"""
		Extract transcript and metadata from a YouTube URL.
		Returns a /investigar-prefixed string ready for classify().

		Raises:
		    ValueError: expected failures (no transcript, private video, bad URL)
		    RuntimeError: transient network errors
		"""
		video_id = self._extract_video_id(url)
		if not video_id:
			raise ValueError("URL de YouTube no reconocida.")

		title, channel = self._fetch_metadata(url)
		segments = self._fetch_transcript(video_id)
		duration = self._calc_duration(segments)
		content = " ".join(s["text"].replace("\n", " ").strip() for s in segments)

		return self._format_result(title, channel, url, duration, content)

	def _extract_video_id(self, url: str) -> str | None:
		m = _VIDEO_ID_RE.search(url)
		return m.group(1) if m else None

	def _fetch_metadata(self, url: str) -> tuple[str, str]:
		oembed_url = f"https://www.youtube.com/oembed?url={url}&format=json"
		try:
			r = httpx.get(oembed_url, timeout=10, follow_redirects=True)
			if r.status_code == 404:
				raise ValueError("Video no disponible o privado.")
			r.raise_for_status()
			data = r.json()
			return data.get("title", "Sin título"), data.get("author_name", "Desconocido")
		except ValueError:
			raise
		except httpx.HTTPStatusError as e:
			if e.response.status_code == 404:
				raise ValueError("Video no disponible o privado.")
			raise RuntimeError(f"Error obteniendo metadata del video: {e}")
		except httpx.RequestError as e:
			raise RuntimeError(f"Error de red al obtener metadata: {e}")

	def _fetch_transcript(self, video_id: str) -> list[dict]:
		try:
			transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)

			# Try priority languages first
			try:
				transcript = transcript_list.find_transcript(_LANG_PRIORITY)
				return list(transcript.fetch())
			except NoTranscriptFound:
				pass

			# Fall back to first available transcript
			all_transcripts = list(transcript_list)
			if not all_transcripts:
				raise ValueError("Este video no tiene transcripción disponible.")
			return list(all_transcripts[0].fetch())

		except TranscriptsDisabled:
			raise ValueError("Este video no tiene transcripción disponible.")
		except ValueError:
			raise
		except Exception as e:
			raise RuntimeError(f"Error obteniendo transcripción: {e}")

	def _calc_duration(self, segments: list[dict]) -> str:
		if not segments:
			return "0:00"
		last = segments[-1]
		total_seconds = int(last.get("start", 0) + last.get("duration", 0))
		minutes, seconds = divmod(total_seconds, 60)
		return f"{minutes}:{seconds:02d}"

	def _format_result(self, title: str, channel: str, url: str, duration: str, content: str) -> str:
		content_truncated = content[:_MAX_CONTENT_CHARS]
		return (
			f"/investigar {title}\n\n"
			f"Fuente: {url}\n"
			f"Canal: {channel}\n"
			f"Duración: {duration}\n"
			f"Tipo: YouTube video\n\n"
			f"{content_truncated}"
		)
