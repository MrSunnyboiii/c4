// Exhaust fixed policies to first win, independently of the segment certificate.
// Input: H prefix|- bottom-pairs|- (e.g. 01.23) overflow-order
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string>
#include <unordered_set>
#include <vector>

using Bits = uint64_t;
struct Play {
    int h;
    std::array<int,5> mate{-1,-1,-1,-1,-1}, u{};
    std::string order, path;
    std::unordered_set<Bits> seen;
    unsigned long long visits = 0;
    Bits bit(int x) const { return Bits(1) << (x*(h+1) + u[x]); }
    bool won(Bits p) const {
        for (int d : {1,h,h+1,h+2}) {
            Bits q = p & (p >> d);
            if (q & (q >> (2*d))) return true;
        }
        return false;
    }
    // At fixed ply, column headers plus A occupancy recover both colors.
    bool find(Bits a, Bits b, int left) {
        Bits bottom=0;
        for (int x=0;x<5;++x) bottom |= Bits(1)<<(x*(h+1));
        if (!seen.insert((a|b)+bottom+a).second) return false;
        ++visits;
        for (int x=0; x<5; ++x) {
            if (u[x]==h) continue;
            Bits aa=a|bit(x);
            path.push_back('0'+x);
            if (won(aa)) return true;
            int y = (!u[x] && mate[x]>=0 && !u[mate[x]]) ? mate[x] : x;
            ++u[x];
            if (u[y]==h) {
                y=-1;
                for (char c : order) if (u[c-'0']<h) {y=c-'0'; break;}
            }
            if (left>1 && y>=0) {
                Bits bb=b|bit(y);
                if (!won(bb)) {
                    ++u[y]; path.push_back('0'+y);
                    if (find(aa,bb,left-1)) return true;
                    --u[y]; path.pop_back();
                }
            }
            --u[x]; path.pop_back();
        }
        return false;
    }
    void run(std::string prefix, std::string pairs) {
        if (h < 4 || h > 11)
            throw std::invalid_argument("the five sentinel-column digits require height 4..11");
        auto sorted = order;
        std::sort(sorted.begin(), sorted.end());
        if (sorted != "01234") throw std::invalid_argument("priority must permute 01234");
        if (pairs != "-" && pairs.size() != 2 && pairs.size() != 5)
            throw std::invalid_argument("expected -, xy, or xy.zw");
        if (pairs.size() == 5 && pairs[2] != '.') throw std::invalid_argument("expected xy.zw");
        for (size_t j=0; pairs!="-" && j<pairs.size();j+=3) {
            int x=pairs[j]-'0', y=pairs[j+1]-'0';
            if (x<0 || x>=5 || y<0 || y>=5 || x==y || mate[x]>=0 || mate[y]>=0)
                throw std::invalid_argument("expected disjoint pairs of distinct columns 0..4");
            mate[x]=y; mate[y]=x;
        }
        Bits a=0,b=0;
        if (prefix!="-") for (char c:prefix) {
            int x=c-'0';
            if (x<0 || x>=5 || u[x]==h) throw std::invalid_argument("illegal prefix drop");
            a |= bit(x);
            if (won(a)) throw std::invalid_argument("a policy search requires a live prefix");
            ++u[x]; std::swap(a,b); path.push_back(c);
        }
        int max=(5*h-path.size()+1)/2;
        for (int d=std::max(1,4-__builtin_popcountll(a));d<=max;++d) {
            seen.clear();
            if (find(a,b,d)) break;
        }
        std::cout << h<<','<<prefix<<','<<pairs<<','<<order<<','
                  <<(path.size()>(prefix=="-"?0:prefix.size())?path:"-")
                  <<','<<visits<<'\n';
    }
};

int main() {
    while (std::cin >> std::ws && !std::cin.eof()) {
        Play g{};
        std::string prefix,pairs;
        if (!(std::cin>>g.h>>prefix>>pairs>>g.order))
            throw std::invalid_argument("expected height, prefix, pairs and priority");
        g.run(prefix,pairs);
    }
}
