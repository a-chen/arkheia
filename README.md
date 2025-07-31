# description


# functionalities
- webapp
- can take in as a form, a transcript file, and a link, as well as a title
- autogenerates the upload date, and tries to decipher source date if there is one included in the transcript
- stores audio transcripts with timestamps
- serves as a hub where one can search for text and have it return related content using RAG (Retrieval Augmented Generation)to return the RAG-enhanced snippet/answer as well as provide the relevant timestamps and the related source. If there is audio linked (do not attempt to store actual audio for MVP), it should be a publically accessible web url, such as YouTube, or Instagram, or a mp3/mp4 file online, or with a relative or absolute file path that goes to the specific relevant timestamp 

# technical
- backend language: golang
- frontend: htmx
- database: chromadb with golang client
