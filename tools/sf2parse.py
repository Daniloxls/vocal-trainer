import struct, sys, json
def parse(path):
    f=open(path,'rb'); data=f.read()
    assert data[:4]==b'RIFF' and data[8:12]==b'sfbk'
    pos=12; chunks={}
    def walk(start,end,prefix=''):
        p=start
        while p<end:
            cid=data[p:p+4]; sz=struct.unpack('<I',data[p+4:p+8])[0]; body=p+8
            if cid==b'LIST':
                lt=data[body:body+4].decode(); walk(body+4,body+sz,lt+'/')
            else:
                chunks[prefix+cid.decode()]=(body,sz)
            p=body+sz+(sz&1)
    walk(12,len(data))
    return data,chunks
def recs(data,chunks,name,fmt):
    b,sz=chunks[name]; n=struct.calcsize(fmt)
    return [struct.unpack(fmt,data[b+i*n:b+(i+1)*n]) for i in range(sz//n)]
if __name__=='__main__':
    data,ch=parse(sys.argv[1]); print({k:v[1] for k,v in ch.items()})
    shdr=recs(data,ch,'pdta/shdr','<20sIIIIIBbHH')
    print(len(shdr),'samples'); 
    for s in shdr[:5]+shdr[-3:]: print(s[0].split(b'\0')[0],s[1:])
