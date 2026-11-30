"""Optional offline clustering. Anonymous voice clusters are never real identities."""
import json
import wave
from pathlib import Path


def label_interval(start,end,turns):
    """Conservative attribution: dominant cluster, little competing speech."""
    if end<=start: return 'unknown'
    scores={}
    for t in turns:
        overlap=max(0,min(end,t['end'])-max(start,t['start']))
        scores[t['speaker']]=scores.get(t['speaker'],0)+overlap
    ranked=sorted(scores.items(),key=lambda x:x[1],reverse=True)
    duration=end-start
    if not ranked or ranked[0][1]/duration<.75 or (len(ranked)>1 and ranked[1][1]/duration>.2):
        return 'unknown'
    return ranked[0][0]


def diarize(wav,segmentation,embedding,out,num_speakers=-1):
    import numpy as np
    import sherpa_onnx as so
    from .core import stable_id
    wav=Path(wav)
    with wave.open(str(wav),'rb') as w:
        if (w.getframerate(),w.getnchannels(),w.getsampwidth())!=(16000,1,2):
            raise ValueError('Diarization requires 16 kHz mono PCM16 WAV')
        samples=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype('float32')/32768
    # Adapted to the public sherpa-onnx configuration API. Models are explicit local files.
    config=so.OfflineSpeakerDiarizationConfig(
        segmentation=so.OfflineSpeakerSegmentationModelConfig(
            pyannote=so.OfflineSpeakerSegmentationPyannoteModelConfig(model=str(segmentation))),
        embedding=so.SpeakerEmbeddingExtractorConfig(model=str(embedding)),
        clustering=so.FastClusteringConfig(num_clusters=num_speakers,threshold=.5),
        min_duration_on=.3,min_duration_off=.5)
    if not config.validate(): raise ValueError('Invalid diarization model paths/configuration')
    engine=so.OfflineSpeakerDiarization(config)
    result=engine.process(samples).sort_by_start_time()
    # Scope clusters to this recording. S01 in another file is NOT the same person.
    scope=stable_id([str(wav.resolve()),wav.stat().st_size])[:8]
    turns=[{'start':float(r.start),'end':float(r.end),'speaker':f'{scope}-S{r.speaker+1:02}'} for r in result]
    Path(out).write_text(json.dumps({'turns':turns,'source':str(wav.resolve()),'warning':'Unverified anonymous clusters; labels are scoped to this recording.'},indent=2),encoding='utf-8')
    return turns
