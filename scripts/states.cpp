// Read the very large monthly Statistics Canada CSV in one pass.
// Only COORDINATE, VALUE and flags are interpreted after the stable unit/vector block.
// Descriptive fields can contain commas. Dimension IDs are checked against WDS by states.py.
#include <charconv>
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

using namespace std;
constexpr int areas = 15, states = 53, products = 22;
constexpr int blank = numeric_limits<int>::min(), absent = blank + 1;

int number(string_view s) {
    int n = 0;
    const auto r = from_chars(s.data(), s.data()+s.size(), n);
    if (r.ec != errc{} || r.ptr != s.data()+s.size() || n <= absent)
        throw runtime_error("Invalid numeric field: " + string(s));
    return n;
}
string_view take(string_view& s, string_view delim) {
    size_t p = s.find(delim);
    if (p == string_view::npos) throw runtime_error("Missing required separator");
    auto v = s.substr(0,p);
    s.remove_prefix(p + delim.size());
    return v;
}

int main(int argc, char** argv) try {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    if (argc != 2) throw runtime_error("Expected number of months since Jan 1990");
    int months = number(argv[1]);
    if (months < 1 || months > 1800) throw runtime_error("Unexpected date range");
    const int stride = products*states*months;
    vector<int> data(areas*2*stride, absent);
    string line;
    getline(cin,line);
    if (line.find("\"VECTOR\",\"COORDINATE\",\"VALUE\",\"STATUS\",\"SYMBOL\",\"TERMINATED\",\"DECIMALS\"")==string::npos)
        throw runtime_error("Changed table layout");
    int published=0, lines=0, suppressed=0;
    constexpr string_view unit = R"(,"Dollars","81","thousands","3","v)";
    constexpr string_view comma = "\",\"";
    while (getline(cin,line)) {
        string_view row(line);
        if (row.size()<85 || row[0]!='"' || row[5]!='-' || row[8]!='"') throw runtime_error("Invalid date");
        int year = number(row.substr(1,4)), month = number(row.substr(6,2));
        int t = (year-1990)*12+month-1;
        if (t<0 || t>=months || month<1 || month>12) throw runtime_error("Month outside coverage");
        auto u = row.rfind(unit);
        if (u == string_view::npos) throw runtime_error("Unexpected currency or scale");
        row.remove_prefix(u+unit.size());
        take(row,comma); // vector number
        int geo = number(take(row,".")), flow = number(take(row,"."));
        int state = number(take(row,".")), hs = number(take(row,comma));
        if (geo<1 || geo>areas || state<1 || state>states || hs<1 || hs>products || flow<1 || flow>4)
            throw runtime_error("Unexpected coordinate");
        ++lines;
        if (flow!=2 && flow!=4) continue; // exclude national total exports and re-exports
        string_view value = take(row,comma), status = take(row,comma);
        if (row.substr(row.size()-3)!="\"0\"") throw runtime_error("Changed precision");
        const int block=(geo-1)*2+(flow==4);
        int& cell=data[block*stride+((hs-1)*states+state-1)*months+t];
        if (cell != absent) throw runtime_error("Duplicate observation");
        if (value.empty() || status=="x" || status=="F" || status==".." || status=="...") {
            cell = blank;
            ++suppressed;
        } else {
            cell=number(value);
            ++published;
        }
    }
    if (!cin.eof() || !published) throw runtime_error("Incomplete input");
    for (int block=0; block<areas*2; ++block) {
        ofstream out(to_string(block)+".json");
        out << '[';
        for (int series=0; series<products*states; ++series) {
            if (series) out << ',';
            out << '[';
            for (int t=0; t<months; ++t) {
                int n = data[block*stride+series*months+t];
                if (t) out << ',';
                if (n==absent || n==blank) out << "null";
                else out << n;
            }
            out << ']';
        }
        out << "]\n";
        out.close();
        if (!out) throw runtime_error("Cannot save monthly series");
    }
    cout << lines << ' ' << published << ' ' << suppressed << '\n';
} catch(const exception& error) {
    cerr << error.what() << '\n';
    return 1;
}
