"""固定合成事件的音画基准；不调用播放器、录音和相机。"""
import csv,sys
from fractions import Fraction as F
AUDIO=48000
RATE=F(30000,1001)
CLOCK=90000
FRAMES=(0,5,30,300,30000,108000)
def anchors(frame):
    if frame<0 or frame%5:raise ValueError('fixture only has exact audio anchors every five frames')
    wall=F(frame,1)/RATE
    return int(wall*AUDIO),int(wall*CLOCK)
def errors(frame,rate=RATE,start=F(0),channels_as_time=1):
    i,p=anchors(frame)
    ta=F(i*channels_as_time,AUDIO)
    tv=start+F(frame,1)/rate
    return ta,tv,tv-ta
def table():
    yield ('scenario','frame[index]','audio_frame[index]','Y_code[count]','Cb_code[count]',
           'Cr_code[count]','video_PTS_truth[tick]','tick_unit[s/tick]','audio[s]',
           'consumer_video[s]','video_minus_audio[s]')
    for name,k,start,spacing in [('exact',RATE,F(0),1),('integer',F(30),F(0),1),
                                  ('offset',RATE,F(1,20),1),('flat_stereo',RATE,F(0),2)]:
        for n in FRAMES:
            i,p=anchors(n)
            yield (name,n,i,81,90,240,p,'1/90000',*errors(n,k,start,spacing))
if __name__=='__main__':csv.writer(sys.stdout,lineterminator='\n').writerows(table())
