#include <algorithm>
#include <iterator>
#include <chrono>
#include <iostream>
#include <map>
#include <list>
#include <sstream>
#include <string>
#include <ctime>
#include <stdexcept>
using namespace std;

// Single instrument. Zero price means market with immediate cancellation of residual.
struct Order { long long id, qty, price; bool buy; };
class Book {
    using Queue = list<Order>;
    using Levels = map<long long, Queue>;
    Levels bids, asks; // negative bid keys put highest bid first
    map<long long, Queue::iterator> active;
    long long seq = 0;
    static long long key(Order o) { return o.buy ? -o.price : o.price; }
public:
    bool cancel(long long id) {
        auto found = active.find(id);
        if (found == active.end()) return false;
        auto it = found->second;
        auto& side = it->buy ? bids : asks;
        auto level = side.find(key(*it));
        level->second.erase(it);
        active.erase(found);
        if (level->second.empty()) side.erase(level);
        return true;
    }
    void submit(bool buy, long long qty, long long price, ostream* out) {
        if (qty <= 0 || price < 0) throw invalid_argument("invalid order");
        Order incoming{++seq,qty,price,buy};
        auto& opposite = buy ? asks : bids;
        while (incoming.qty && !opposite.empty()) {
            auto level = opposite.begin();
            auto& maker = level->second.front();
            if (price && (buy ? maker.price > price : maker.price < price)) break;
            auto size = min(incoming.qty, maker.qty);
            if (out) *out << "F " << seq << ' ' << maker.id << ' ' << size << ' ' << maker.price << '\n';
            incoming.qty -= size;
            maker.qty -= size;
            if (!maker.qty) cancel(maker.id);
        }
        if (price && incoming.qty) {
            auto& queue = (buy ? bids : asks)[key(incoming)];
            queue.push_back(incoming);
            active.emplace(seq,prev(queue.end()));
        }
        if (out) *out << "A " << seq << ' ' << (price ? incoming.qty : 0) << ' ' << (price ? 0 : incoming.qty) << '\n';
    }
};

int main(int argc, char** argv) {
    Book book;
    if (argc == 2 && string(argv[1]) == "--bench") {
        auto start = chrono::steady_clock::now();
        for (int i=0; i<500000; ++i) {
            book.submit(true,1,100,nullptr);
            book.submit(false,1,0,nullptr);
        }
        cout << 1e6 / chrono::duration<double>(chrono::steady_clock::now()-start).count() << " orders per second\n";
        return 0;
    }
    string line;
    while (getline(cin,line)) {
        istringstream in(line);
        string op, extra;
        long long n,p;
        if (in >> op >> n && n>0) {
            if (op=="C" && !(in>>extra)) {
                cout << "C " << n << ' ' << book.cancel(n) << '\n';
                continue;
            }
            if ((op=="B" || op=="S") && in>>p && p>=0 && !(in>>extra)) {
                book.submit(op=="B",n,p,&cout);
                continue;
            }
        }
        cout << "ERROR\n";
    }
}

