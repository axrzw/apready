// My Ready AP: Geometry Dash for Archipelago (GD 2.2091, Geode 6). Written for My Ready AP.
//
// The mod only does the game side; the "Geometry Dash MRAP Client" (an Archipelago Launcher component) talks to
// the room. They share text files in %LOCALAPPDATA%/MyReadyAP/gd (format in apworld/gd_mrap/bridge.py):
//   inbox.txt  (client -> mod): which official levels are open / locked / done, Death Links, traps, item notes
//   events.txt (mod -> client): "beat <seed> <idx> <coin mask>" and "death <seed> <idx>"
// The mod never connects anywhere and only writes inside that folder.
#include <Geode/Geode.hpp>
#include <Geode/modify/CCScheduler.hpp>
#include <Geode/modify/GJBaseGameLayer.hpp>
#include <Geode/modify/LevelPage.hpp>
#include <Geode/modify/PlayLayer.hpp>
#include <Geode/ui/Notification.hpp>

#include <climits>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <map>
#include <sstream>
#include <string>
#include <vector>

using namespace geode::prelude;
namespace fs = std::filesystem;

namespace mrap {

struct LevelInfo {
    int state = 0;           // 0 open, 1 locked, 2 done
    int coinMask = 0;        // coins already sent
    std::string why;
};

struct Inbox {
    bool ok = false;
    std::string seed;
    std::map<int, LevelInfo> levels;
    bool deathLink = false;
    int traps = 0;
    long long killId = 0;
    std::string killCause;
    std::vector<std::pair<long long, std::string>> notes;
};

static Inbox g_inbox;
static bool g_firstRead = true;
static long long g_lastKill = 0;
static long long g_lastNote = 0;
static int g_trapsUsed = 0;             // No Practice Traps already used this seed (saved in mod_state.txt)
static std::string g_trapsSeed;

static fs::path folder() {
    static fs::path dir = [] {
        fs::path p;
#ifdef _WIN32
        if (const wchar_t* la = _wgetenv(L"LOCALAPPDATA")) p = fs::path(la);    // wide: any user name works
#else
        if (const char* la = std::getenv("HOME")) p = fs::path(la);
#endif
        if (p.empty()) p = fs::temp_directory_path();
        p = p / "MyReadyAP" / "gd";
        std::error_code ec;
        fs::create_directories(p, ec);
        return p;
    }();
    return dir;
}

static std::string rest(std::istringstream& in) {
    std::string s;
    std::getline(in, s);
    auto b = s.find_first_not_of(' ');
    return b == std::string::npos ? std::string() : s.substr(b);
}

static void readInbox() {
    std::ifstream f(folder() / "inbox.txt");
    if (!f) return;
    Inbox in;
    std::string line;
    bool end = false;
    while (std::getline(f, line)) {
        std::istringstream ls(line);
        std::string key;
        ls >> key;
        if (key == "seed") ls >> in.seed;
        else if (key == "level") {
            int idx = 0;
            LevelInfo lv;
            ls >> idx >> lv.state >> lv.coinMask;
            lv.why = rest(ls);
            in.levels[idx] = lv;
        } else if (key == "dl") { int v = 0; ls >> v; in.deathLink = v != 0; }
        else if (key == "trap") ls >> in.traps;
        else if (key == "kill") { ls >> in.killId; in.killCause = rest(ls); }
        else if (key == "note") { long long n = 0; ls >> n; in.notes.push_back({n, rest(ls)}); }
        else if (key == "end") end = true;
    }
    if (!end || in.seed.empty()) return;          // half-written: keep the last good one
    in.ok = true;
    g_inbox = std::move(in);
    if (g_trapsSeed != g_inbox.seed) {          // traps used are counted per seed
        g_trapsSeed = g_inbox.seed;
        g_trapsUsed = 0;
        std::ifstream st(folder() / "mod_state.txt");
        std::string seed;
        int used = 0;
        if (st >> seed >> used && seed == g_inbox.seed) g_trapsUsed = used;
    }
}

static void saveTraps() {
    std::ofstream(folder() / "mod_state.txt") << g_inbox.seed << " " << g_trapsUsed << "\n";
}

static void event(std::string const& text) {
    if (!g_inbox.ok) return;
    std::ofstream(folder() / "events.txt", std::ios::app) << text << "\n";
}

// The official level (1..22) this GJGameLevel is, when the seed knows it; else -1.
static int levelIdx(GJGameLevel* level) {
    if (!level || !g_inbox.ok || level->m_levelType != GJLevelType::Main) return -1;
    int id = level->m_levelID.value();
    return g_inbox.levels.count(id) ? id : -1;
}

static LevelInfo const* info(int idx) {
    auto it = g_inbox.levels.find(idx);
    return it == g_inbox.levels.end() ? nullptr : &it->second;
}

static void notify(std::string const& text, NotificationIcon icon, float time = 3.f) {
    Notification::create(text, icon, time)->show();
}

}  // namespace mrap

// ------------------------------------------------------------------ level select: status line + lock
class $modify(MRAPLevelPage, LevelPage) {
    void updateDynamicPage(GJGameLevel* level) {
        LevelPage::updateDynamicPage(level);
        if (!m_levelDisplay) return;
        if (auto* old = m_levelDisplay->getChildByID("status"_spr)) old->removeFromParent();
        mrap::readInbox();
        int idx = mrap::levelIdx(level);
        auto const* lv = idx < 0 ? nullptr : mrap::info(idx);
        if (!lv) return;
        int coins = (lv->coinMask & 1) + ((lv->coinMask >> 1) & 1) + ((lv->coinMask >> 2) & 1);
        std::string text = lv->state == 2 ? "Archipelago: done (" + std::to_string(coins) + "/3 coins)"
                         : lv->state == 1 ? "Archipelago: locked, " + lv->why
                                          : "Archipelago: open";
        auto* label = CCLabelBMFont::create(text.c_str(), "bigFont.fnt");
        label->setID("status"_spr);
        label->limitLabelWidth(m_levelDisplay->getContentSize().width - 20.f, .35f, .1f);
        label->setColor(lv->state == 2 ? ccColor3B{120, 255, 120} : lv->state == 1 ? ccColor3B{255, 110, 110}
                                                                                    : ccColor3B{255, 210, 90});
        label->setPosition({m_levelDisplay->getContentSize().width / 2, 12.f});
        m_levelDisplay->addChild(label, 50);
    }

    void onPlay(CCObject* sender) {
        mrap::readInbox();
        int idx = mrap::levelIdx(m_level);
        auto const* lv = idx < 0 ? nullptr : mrap::info(idx);
        if (lv && lv->state == 1) {
            mrap::notify("Locked by Archipelago: " + lv->why, NotificationIcon::Error, 4.f);
            return;
        }
        LevelPage::onPlay(sender);
    }
};

// ------------------------------------------------------------------ playing a level
class $modify(MRAPPlayLayer, PlayLayer) {
    struct Fields {
        int idx = -1;
        bool noPractice = false;
        bool ourKill = false;
        bool diedThisAttempt = false;
        int runCoins = 0;            // coins picked up on this attempt (bit n-1 = coin n)
    };

    void startGame() {
        PlayLayer::startGame();
        mrap::readInbox();
        auto f = m_fields.self();
        f->idx = mrap::levelIdx(m_level);
        if (f->idx < 0) return;
        auto const* lv = mrap::info(f->idx);
        if (lv && lv->state == 1) {      // reached some other way than the level page: it doesn't count
            mrap::notify("Archipelago: this level is locked, it won't count (" + lv->why + ")", NotificationIcon::Error, 4.f);
            f->idx = -1;
            return;
        }
        if (mrap::g_trapsUsed < mrap::g_inbox.traps) {
            ++mrap::g_trapsUsed;
            mrap::saveTraps();
            f->noPractice = true;
            if (m_isPracticeMode) PlayLayer::togglePracticeMode(false);
            mrap::notify("No Practice Trap: no practice mode on this level", NotificationIcon::Warning, 4.f);
        }
    }

    void resetLevel() {
        PlayLayer::resetLevel();
        m_fields->runCoins = 0;
        m_fields->diedThisAttempt = false;
    }

    void togglePracticeMode(bool practiceMode) {
        if (practiceMode && m_fields->noPractice) {
            mrap::notify("No Practice Trap: practice mode is off for this level", NotificationIcon::Warning);
            return;
        }
        PlayLayer::togglePracticeMode(practiceMode);
    }

    void levelComplete() {
        PlayLayer::levelComplete();
        auto f = m_fields.self();
        if (f->idx < 0) return;
        if (m_isPracticeMode) {
            mrap::notify("Archipelago: practice runs don't count", NotificationIcon::Info);
            return;
        }
        int mask = f->runCoins;
        auto* stats = GameStatsManager::sharedState();
        for (int n = 1; n <= 3 && stats; ++n) {
            char const* key = m_level->getCoinKey(n);
            if (key && stats->hasSecretCoin(key)) mask |= 1 << (n - 1);
        }
        mrap::event("beat " + mrap::g_inbox.seed + " " + std::to_string(f->idx) + " " + std::to_string(mask));
        mrap::notify("Archipelago: level beaten, check sent", NotificationIcon::Success);
    }

    void destroyPlayer(PlayerObject* player, GameObject* object) {
        bool wasDead = player && player->m_isDead;
        PlayLayer::destroyPlayer(player, object);
        auto f = m_fields.self();
        if (!player || wasDead || !player->m_isDead || object == m_anticheatSpike) return;
        if (f->ourKill) { f->ourKill = false; f->diedThisAttempt = true; return; }
        if (f->idx < 0 || m_isPracticeMode || f->diedThisAttempt || !mrap::g_inbox.deathLink) return;
        f->diedThisAttempt = true;
        mrap::event("death " + mrap::g_inbox.seed + " " + std::to_string(f->idx));
    }

    void mrapCoin(GameObject* coin) {
        if (!m_coinArray || m_fields->idx < 0) return;
        unsigned int i = m_coinArray->indexOfObject(coin);
        if (i != UINT_MAX && i < 3) m_fields->runCoins |= 1 << i;
    }

    // A Death Link from someone else: end this attempt (not in practice mode, where it would only respawn).
    void mrapKill(std::string const& cause) {
        auto f = m_fields.self();
        if (f->idx < 0 || !m_player1 || m_player1->m_isDead) return;
        mrap::notify("Death Link: " + cause, NotificationIcon::Error, 3.f);
        f->ourKill = true;
        this->destroyPlayer(m_player1, nullptr);
    }
};

class $modify(MRAPGameLayer, GJBaseGameLayer) {
    // (collectedObject is inlined on Windows in 2.2091; pickupItem sees the coins.)
    void pickupItem(EffectGameObject* object) {
        GJBaseGameLayer::pickupItem(object);
        auto* pl = PlayLayer::get();
        if (pl && static_cast<GJBaseGameLayer*>(pl) == this && object &&
            object->m_objectType == GameObjectType::SecretCoin)
            static_cast<MRAPPlayLayer*>(pl)->mrapCoin(object);
    }
};

// ------------------------------------------------------------------ twice a second: notes and Death Links
class $modify(MRAPScheduler, CCScheduler) {
    void update(float dt) {
        CCScheduler::update(dt);
        static float acc = 0.f;
        acc += dt;
        if (acc < .5f) return;
        acc = 0.f;
        mrap::readInbox();
        if (!mrap::g_inbox.ok) return;
        if (mrap::g_firstRead) {                       // what was there before the game started is old news
            mrap::g_firstRead = false;
            mrap::g_lastKill = mrap::g_inbox.killId;
            for (auto& n : mrap::g_inbox.notes) mrap::g_lastNote = std::max(mrap::g_lastNote, n.first);
            mrap::notify("Archipelago: connected to the client", NotificationIcon::Success);
            return;
        }
        for (auto& n : mrap::g_inbox.notes) {
            if (n.first <= mrap::g_lastNote) continue;
            mrap::g_lastNote = n.first;
            mrap::notify(n.second, n.second.find("Trap") != std::string::npos ? NotificationIcon::Warning
                                                                               : NotificationIcon::Success);
        }
        if (mrap::g_inbox.killId > mrap::g_lastKill) {
            mrap::g_lastKill = mrap::g_inbox.killId;
            if (auto* pl = PlayLayer::get(); pl && mrap::g_inbox.deathLink && !pl->m_isPracticeMode)
                static_cast<MRAPPlayLayer*>(pl)->mrapKill(mrap::g_inbox.killCause);
        }
    }
};
