// SPDX-License-Identifier: GPL-2.0-or-later
// KWin's own touchDown and touchUp, cut out of its source by test-touchup, with small stand-ins for Qt.
// notify() does what waking the last screen does in KWin: Workspace::wakeUp() deletes the filter at once.
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <memory>
#include <vector>
typedef int32_t qint32;
struct QPointF {};
static int64_t now = 0;
struct App { int doubleClickInterval() { return 400; } } app; static App *qApp = &app;
struct QElapsedTimer {
    int64_t t1 = INT64_MIN, t2 = INT64_MIN;
    bool isValid() const { return t1 != INT64_MIN; }
    void start() { t1 = now; t2 = 0; }
    void restart() { start(); }
    int64_t elapsed() const { return now - t1; }
    void invalidate() { t1 = t2 = INT64_MIN; }
};
template<class T> struct QList : std::vector<T> {
    bool isEmpty() const { return this->empty(); }
    void removeAll(T v) { this->erase(std::remove(this->begin(), this->end(), v), this->end()); }
    QList &operator<<(T v) { this->push_back(v); return *this; }
};
struct DpmsInputEventFilter {
    bool touchDown(qint32 id, const QPointF &pos, std::chrono::microseconds time);
    bool touchUp(qint32 id, std::chrono::microseconds time);
    void notify();
    QElapsedTimer m_doubleTapTimer;
    QList<qint32> m_touchPoints;
    bool m_secondTap = false, m_enableDoubleTap = true;
};
static std::unique_ptr<DpmsInputEventFilter> filter;
static int woken = 0;
void DpmsInputEventFilter::notify() { woken++; filter.reset(); }
#include "cut.inc"
static void tap(int at, int id = 0) { now = at; if (filter) filter->touchDown(id, {}, {}); now = at + 50; if (filter) filter->touchUp(id, {}); }
static bool is(const char *what, bool ok) { printf("%s %s\n", ok ? "ok   " : "WRONG", what); return ok; }
int main()
{
    bool ok = true;
    auto fresh = [] { woken = 0; filter = std::make_unique<DpmsInputEventFilter>(); };
    fresh(); tap(1000); ok &= is("one tap does not wake", woken == 0 && filter);
    tap(3000); ok &= is("a second tap much later does not wake", woken == 0 && filter);
    tap(3200); ok &= is("two quick taps wake, once", woken == 1 && !filter);
    fresh(); now = 1000; filter->touchDown(0, {}, {}); filter->touchDown(1, {}, {}); filter->touchUp(0, {}); filter->touchUp(1, {});
    ok &= is("two fingers at once do not wake", woken == 0 && filter);
    fresh(); tap(1000); now = 1300; filter->touchDown(0, {}, {}); now = 1900; filter->touchUp(0, {});
    ok &= is("a second tap held too long does not wake", woken == 0 && filter);
    tap(2500); tap(2700); ok &= is("  and two quick taps after it do", woken == 1);
    return !ok;
}
