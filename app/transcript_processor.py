from typing import List, Optional, Dict, Any
import re
from datetime import datetime, timedelta
from pydantic import BaseModel
import pysrt
import webvtt
from io import StringIO
import logging

logger = logging.getLogger(__name__)


class TranscriptChunk(BaseModel):
    id: str
    text: str
    start_time: float  # seconds
    end_time: float    # seconds
    metadata: Dict[str, Any]


class TranscriptMetadata(BaseModel):
    title: str
    source_url: Optional[str] = None
    upload_date: datetime
    source_date: Optional[datetime] = None
    duration: Optional[float] = None
    chunk_count: int = 0


class TranscriptProcessor:
    def __init__(self, chunk_duration: int = 30, overlap_duration: int = 5):
        self.chunk_duration = chunk_duration  # seconds
        self.overlap_duration = overlap_duration  # seconds
        self.date_patterns = [
            r'\b(\d{1,2})[/\-](\d{1,2})[/\-](\d{4})\b',  # MM/DD/YYYY or MM-DD-YYYY
            r'\b(\d{4})[/\-](\d{1,2})[/\-](\d{1,2})\b',  # YYYY/MM/DD or YYYY-MM-DD
            r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),?\s+(\d{4})\b',
            r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2}),?\s+(\d{4})\b',
        ]
    
    def process_file(self, file_content: str, filename: str, title: str, source_url: Optional[str] = None) -> tuple[List[TranscriptChunk], TranscriptMetadata]:
        """Process a transcript file and return chunks with metadata."""
        try:
            # Determine file format and parse
            if filename.lower().endswith('.srt'):
                subtitle_entries = self._parse_srt(file_content)
            elif filename.lower().endswith('.vtt'):
                subtitle_entries = self._parse_vtt(file_content)
            else:
                raise ValueError(f"Unsupported file format: {filename}")
            
            if not subtitle_entries:
                raise ValueError("No subtitle entries found in file")
            
            # Extract dates from content
            source_date = self._extract_dates(file_content)
            
            # Calculate duration
            duration = max(entry['end'] for entry in subtitle_entries) if subtitle_entries else 0
            
            # Create chunks
            chunks = self._create_chunks(subtitle_entries, title, source_url)
            
            # Create metadata
            metadata = TranscriptMetadata(
                title=title,
                source_url=source_url,
                upload_date=datetime.now(),
                source_date=source_date,
                duration=duration,
                chunk_count=len(chunks)
            )
            
            logger.info(f"Processed {filename}: {len(chunks)} chunks, duration: {duration:.1f}s")
            return chunks, metadata
        
        except Exception as e:
            logger.error(f"Error processing file {filename}: {e}")
            raise
    
    def _parse_srt(self, content: str) -> List[Dict[str, Any]]:
        """Parse SRT subtitle format."""
        try:
            subs = pysrt.from_string(content)
            entries = []
            
            for sub in subs:
                start_time = self._time_to_seconds(sub.start)
                end_time = self._time_to_seconds(sub.end)
                
                entries.append({
                    'start': start_time,
                    'end': end_time,
                    'text': sub.text.replace('\n', ' ').strip()
                })
            
            return entries
        except Exception as e:
            logger.error(f"Error parsing SRT: {e}")
            raise ValueError(f"Invalid SRT format: {e}")
    
    def _parse_vtt(self, content: str) -> List[Dict[str, Any]]:
        """Parse VTT subtitle format."""
        try:
            # Create a StringIO object from the content
            vtt_file = StringIO(content)
            captions = webvtt.read_buffer(vtt_file)
            entries = []
            
            for caption in captions:
                start_time = self._webvtt_time_to_seconds(caption.start)
                end_time = self._webvtt_time_to_seconds(caption.end)
                
                entries.append({
                    'start': start_time,
                    'end': end_time,
                    'text': caption.text.replace('\n', ' ').strip()
                })
            
            return entries
        except Exception as e:
            logger.error(f"Error parsing VTT: {e}")
            raise ValueError(f"Invalid VTT format: {e}")
    
    def _time_to_seconds(self, time_obj) -> float:
        """Convert pysrt time object to seconds."""
        return (time_obj.hours * 3600 + 
                time_obj.minutes * 60 + 
                time_obj.seconds + 
                time_obj.milliseconds / 1000.0)
    
    def _webvtt_time_to_seconds(self, time_str: str) -> float:
        """Convert WebVTT time string to seconds."""
        try:
            # Handle formats like "00:01:23.456" or "01:23.456"
            parts = time_str.split(':')
            if len(parts) == 3:  # HH:MM:SS.mmm
                hours, minutes, seconds = parts
                return float(hours) * 3600 + float(minutes) * 60 + float(seconds)
            elif len(parts) == 2:  # MM:SS.mmm
                minutes, seconds = parts
                return float(minutes) * 60 + float(seconds)
            else:
                return float(time_str)
        except ValueError:
            logger.warning(f"Could not parse time: {time_str}")
            return 0.0
    
    def _create_chunks(self, subtitle_entries: List[Dict[str, Any]], title: str, source_url: Optional[str]) -> List[TranscriptChunk]:
        """Create transcript chunks with overlapping windows."""
        chunks = []
        chunk_id = 0
        
        # Sort entries by start time
        subtitle_entries.sort(key=lambda x: x['start'])
        
        current_time = 0
        while current_time < max(entry['end'] for entry in subtitle_entries):
            chunk_end_time = current_time + self.chunk_duration
            
            # Find all subtitle entries that overlap with this chunk
            chunk_entries = [
                entry for entry in subtitle_entries
                if entry['start'] < chunk_end_time and entry['end'] > current_time
            ]
            
            if not chunk_entries:
                current_time += self.chunk_duration - self.overlap_duration
                continue
            
            # Combine text from overlapping entries
            chunk_text = ' '.join(entry['text'] for entry in chunk_entries)
            chunk_text = self._clean_text(chunk_text)
            
            # Skip if chunk is too short
            if len(chunk_text.strip()) < 10:
                current_time += self.chunk_duration - self.overlap_duration
                continue
            
            # Get actual start and end times from the entries
            actual_start = min(entry['start'] for entry in chunk_entries)
            actual_end = max(entry['end'] for entry in chunk_entries)
            
            # Create metadata for this chunk
            metadata = {
                'title': title,
                'source_url': source_url or '',
                'start_time': actual_start,
                'end_time': actual_end,
                'timestamp': self._format_timestamp(actual_start),
                'chunk_index': chunk_id,
                'duration': actual_end - actual_start
            }
            
            chunks.append(TranscriptChunk(
                id=f"{title}_{chunk_id:04d}",
                text=chunk_text,
                start_time=actual_start,
                end_time=actual_end,
                metadata=metadata
            ))
            
            chunk_id += 1
            current_time += self.chunk_duration - self.overlap_duration
        
        return chunks
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize transcript text."""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove common transcript artifacts
        text = re.sub(r'\[.*?\]', '', text)  # Remove [brackets]
        text = re.sub(r'\(.*?\)', '', text)  # Remove (parentheses) - be careful with this
        text = re.sub(r'>>.*?:', '', text)   # Remove speaker indicators like ">>JOHN:"
        
        # Clean up punctuation
        text = re.sub(r'[^\w\s\.,!?;:\'-]', '', text)
        
        return text.strip()
    
    def _format_timestamp(self, seconds: float) -> str:
        """Format seconds to HH:MM:SS format."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    def _extract_dates(self, content: str) -> Optional[datetime]:
        """Extract potential dates from transcript content."""
        for pattern in self.date_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                try:
                    # Try to parse the date
                    date_str = match.group()
                    # This is a simple implementation - you might want to use dateutil.parser for better parsing
                    if '/' in date_str or '-' in date_str:
                        # Handle different date formats
                        for fmt in ['%m/%d/%Y', '%Y/%m/%d', '%m-%d-%Y', '%Y-%m-%d']:
                            try:
                                return datetime.strptime(date_str, fmt)
                            except ValueError:
                                continue
                    else:
                        # Handle month name formats
                        for fmt in ['%B %d %Y', '%b %d %Y', '%B %d, %Y', '%b %d, %Y']:
                            try:
                                return datetime.strptime(date_str, fmt)
                            except ValueError:
                                continue
                except Exception:
                    continue
        
        return None


# Global instance
transcript_processor = TranscriptProcessor()