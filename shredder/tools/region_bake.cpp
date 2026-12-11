// QMS2: losslessly packed rectangle geometry with bounded RGB approximation.
// Every region has per-channel range <= 2 * tolerance; its midpoint colour
// therefore differs by at most tolerance from every original covered pixel.
// No image or movie texture is stored in this mesh cache.
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
#include <unordered_map>
#include <zlib.h>
struct Rect {uint16_t x,y,w,h;uint32_t c;std::array<int,3> lo,hi;};
void a16(std::vector<uint8_t>&a,uint16_t v){a.push_back(v&255);a.push_back(v>>8);}
void a32(std::vector<uint8_t>&a,uint32_t v){for(int i=0;i<4;i++)a.push_back((v>>(8*i))&255);}
int main(int argc,char**argv){
 if(argc<6){std::cerr<<"Usage: region_bake width height tolerance output_dir first_frame [max_frames]\nReads RGB24 stdin\n";return 2;}
 int W=std::stoi(argv[1]),H=std::stoi(argv[2]),q=std::stoi(argv[3]),first=std::stoi(argv[5]),limit=argc>6?std::stoi(argv[6]):2147483647;std::string outdir=argv[4];
 if(W<1||W>4095||H<1||H>65535||q<0||q>127||first<0||limit<0){std::cerr<<"Invalid dimensions, tolerance, or frame range\n";return 2;}
 std::filesystem::create_directories(outdir);
 std::vector<uint8_t> im((size_t)W*H*3);std::vector<Rect> rects;std::unordered_map<uint64_t,int> prev,curr;
 for(int f=first;f<first+limit;f++){
  std::cin.read((char*)im.data(),im.size());auto n=std::cin.gcount();if(!n)break;if(n!=(long)im.size())return 3;
  auto start=std::chrono::steady_clock::now();rects.clear();prev.clear();
  for(int y=0;y<H;y++){
   auto row=im.data()+(size_t)y*W*3;
   curr.clear();
   for(int x=0;x<W;){
    std::array<int,3> lo={row[x*3],row[x*3+1],row[x*3+2]},hi=lo;int e=x+1;
    for(;e<W;e++) {
     bool ok=true;for(int ch=0;ch<3;ch++)if(std::max(hi[ch],(int)row[e*3+ch])-std::min(lo[ch],(int)row[e*3+ch])>2*q){ok=false;break;}
     if(!ok)break;
     for(int ch=0;ch<3;ch++){lo[ch]=std::min(lo[ch],(int)row[e*3+ch]);hi[ch]=std::max(hi[ch],(int)row[e*3+ch]);}
    }
    uint64_t key=(uint64_t)x<<12|(e-x);auto it=prev.find(key);int idx=-1;
    if(it!=prev.end()) {
     auto &r=rects[it->second];bool ok=true;
     for(int ch=0;ch<3;ch++)if(std::max(hi[ch],r.hi[ch])-std::min(lo[ch],r.lo[ch])>2*q)ok=false;
     if(ok){idx=it->second;r.h++;for(int ch=0;ch<3;ch++){r.lo[ch]=std::min(lo[ch],r.lo[ch]);r.hi[ch]=std::max(hi[ch],r.hi[ch]);}r.c=((r.lo[0]+r.hi[0]+1)/2)|((r.lo[1]+r.hi[1]+1)/2<<8)|((r.lo[2]+r.hi[2]+1)/2<<16);}
    }
    if(idx<0){idx=rects.size();uint32_t c=((lo[0]+hi[0]+1)/2)|((lo[1]+hi[1]+1)/2<<8)|((lo[2]+hi[2]+1)/2<<16);rects.push_back({(uint16_t)x,(uint16_t)y,(uint16_t)(e-x),1,c,lo,hi});}
    curr.emplace(key,idx);x=e;
   }
   prev.swap(curr);
  }
  std::vector<uint8_t> raw;raw.reserve(16+rects.size()*11);raw.insert(raw.end(),{'Q','M','S','2'});a16(raw,W);a16(raw,H);a32(raw,rects.size());a32(raw,q);
  for(int a=0;a<4;a++)for(const auto&r:rects)a16(raw,a==0?r.x:a==1?r.y:a==2?r.w:r.h);
  for(int c=0;c<3;c++)for(const auto&r:rects)raw.push_back((r.c>>(8*c))&255);
  uLongf zn=compressBound(raw.size());std::vector<uint8_t> z(zn);if(compress2(z.data(),&zn,raw.data(),raw.size(),6)!=Z_OK)return 4;
  char name[64];std::snprintf(name,sizeof(name),"frame_%06d.qmsz",f);std::ofstream out(outdir+"/"+name,std::ios::binary);out.write((char*)z.data(),zn);if(!out){std::cerr<<"Cannot write mesh cache\n";return 5;}
  double sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();std::cerr<<"{\"frame\":"<<f<<",\"rectangles\":"<<rects.size()<<",\"bytes\":"<<zn<<",\"seconds\":"<<sec<<"}\n";
 }
}
