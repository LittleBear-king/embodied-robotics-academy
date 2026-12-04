"""本地 PCM 实验，演示字节化与帧，不操作实际音频设备。"""
import csv
import sys

def unpack(data,width,byteorder,signed):
    if width not in (1,2,3,4) or byteorder not in ('little','big'):
        raise ValueError('unsupported format')
    if len(data)%width: raise ValueError('incomplete sample')
    return [int.from_bytes(data[i:i+width],byteorder,signed=signed)
            for i in range(0,len(data),width)]

def interleaved(data,channels,width,byteorder,signed):
    if channels<1 or width not in (1,2,3,4) or len(data)%(channels*width):
        raise ValueError('incomplete frame')
    samples=unpack(data,width,byteorder,signed)
    return [tuple(samples[i:i+channels]) for i in range(0,len(samples),channels)]

def sign_extend(raw,bits):
    if bits<1 or not 0<=raw<(1<<bits): raise ValueError('invalid code')
    return raw-(1<<bits) if raw&(1<<(bits-1)) else raw

def table():
    yield ('fixture','hex_bytes','sample_bytes','byte_order','signed','decoded_count')
    for width in (1,2,3):
        scale=1<<(width*8-1)
        for number in (0,1,-1,-scale,scale-1):
            data=number.to_bytes(width,'little',signed=True)
            for order in ('little','big'):
                for signed in (True,False):
                    yield (f'S{width*8}_{number}',data.hex(' '),width,order,
                           int(signed),unpack(data,width,order,signed)[0])
if __name__=='__main__':
    csv.writer(sys.stdout,lineterminator='\n').writerows(table())
