"""Dependency-free PCM16 level checks. Levels are not a speech detector."""
from array import array
import math
import sys
import wave


def resolve_device(device):
    if isinstance(device,str) and device.strip().isdigit():
        return int(device.strip())
    return device


def pcm_stats(data):
    samples=array('h');samples.frombytes(bytes(data))
    if sys.byteorder!='little':samples.byteswap()
    return len(samples),sum(int(s)*int(s) for s in samples),max((abs(s) for s in samples),default=0),sum(abs(s)>=32760 for s in samples)


def levels(count,squares,peak,clipped=0):
    rms=math.sqrt(squares/count) if count else 0
    return {'samples':count,'rms_dbfs':round(20*math.log10(rms/32768),1) if rms else None,
            'peak_dbfs':round(20*math.log10(peak/32768),1) if peak else None,
            'digital_silence':bool(count and peak==0),
            'clipped_fraction':round(clipped/count,5) if count else 0}


def inspect_wav(path):
    with wave.open(str(path),'rb') as w:
        result={'channels':w.getnchannels(),'sample_width':w.getsampwidth(),'sample_rate':w.getframerate(),
                'frames':w.getnframes(),'duration_s':round(w.getnframes()/w.getframerate(),3)}
        if result['channels']!=1 or result['sample_width']!=2 or result['sample_rate']!=16000:
            return {**result,'compatible':False,'warning':'Expected 16 kHz mono PCM16 for the current transcription adapter'}
        count=squares=peak=clipped=0
        while data:=w.readframes(65536):
            n,s,p,c=pcm_stats(data);count+=n;squares+=s;peak=max(peak,p);clipped+=c
    measured=levels(count,squares,peak,clipped)
    return {**result,**measured,'compatible':True,'warnings':level_warnings(measured)}


def level_warnings(measured):
    warnings=[]
    if not measured['samples']:warnings.append('No finalized audio samples. The WAV may still be open or incomplete.')
    elif measured['digital_silence']:warnings.append('All samples are zero. Check selected input, mute and Windows microphone permissions.')
    elif measured['rms_dbfs'] < -50:warnings.append('Very low overall level. Listen to the WAV; this is a heuristic, not proof of missing speech.')
    if measured['clipped_fraction']>.01:warnings.append('Frequent near-full-scale samples; check gain and audible distortion.')
    return warnings
