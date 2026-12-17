System.register([], function (_export, _context) {
  "use strict";

  var cc, aeonEarlyRemote, Application;
  function _classCallCheck(instance, Constructor) { if (!(instance instanceof Constructor)) { throw new TypeError("Cannot call a class as a function"); } }
  function _defineProperties(target, props) { for (var i = 0; i < props.length; i++) { var descriptor = props[i]; descriptor.enumerable = descriptor.enumerable || false; descriptor.configurable = true; if ("value" in descriptor) descriptor.writable = true; Object.defineProperty(target, _toPropertyKey(descriptor.key), descriptor); } }
  function _createClass(Constructor, protoProps, staticProps) { if (protoProps) _defineProperties(Constructor.prototype, protoProps); if (staticProps) _defineProperties(Constructor, staticProps); Object.defineProperty(Constructor, "prototype", { writable: false }); return Constructor; }
  function _toPropertyKey(arg) { var key = _toPrimitive(arg, "string"); return typeof key === "symbol" ? key : String(key); }
  function _toPrimitive(input, hint) { if (typeof input !== "object" || input === null) return input; var prim = input[Symbol.toPrimitive]; if (prim !== undefined) { var res = prim.call(input, hint || "default"); if (typeof res !== "object") return res; throw new TypeError("@@toPrimitive must return a primitive value."); } return (hint === "string" ? String : Number)(input); }
  function _typeof(o) { "@babel/helpers - typeof"; return _typeof = "function" == typeof Symbol && "symbol" == typeof Symbol.iterator ? function (o) { return typeof o; } : function (o) { return o && "function" == typeof Symbol && o.constructor === Symbol && o !== Symbol.prototype ? "symbol" : typeof o; }, _typeof(o); }
  /**
   * 提早載入遠端公版（aeon 預設行為）
   *
   * 原流程要等主場景（含 Entry 引用的 loading 頁、特色頁圖片，可達數 MB）全部載完，Entry.onLoad 才開始
   * versions.json → chunks → aeon-script → aeon-loading 這條串行鏈。這裡在引擎一啟動就先抓 versions.json，
   * 拿到版本號後對 chunks 與兩個 bundle 的 config / index 下 preload，讓下載和 game.init、主場景載入同時進行。
   *
   * - 只下載、不執行：腳本仍由 Entry.onLoad 照原順序執行。aeon-script 求值時會從場景找 Entry
   *   （earlyLaunch.ts），提早執行會找不到。
   * - versions.json 的 Promise 掛在 globalThis.__aeonEarlyRemote，由 Entry.loadRemoteVersion 取用一次；
   *   網址和 Entry 算的不同就不沿用、走原流程，最多白下載幾個檔，不影響正確性。
   * - host / remoteName 照 Entry.onLoad 的規則算（LobbyData.cdnHost、localhost／IP 改走測試站 aeond）。
   *   這時還讀不到場景上的 Entry，所以 remote / outsourcing 由建置時寫進上面的 aeonEarlyRemote。
   * - preload 的 crossorigin 要和實際請求一致才會共用同一份下載（不一致會下載兩次）：SystemJS 只對跨網域
   *   設 crossOrigin = 'anonymous'；downloadScript 一律 anonymous；config 走 XHR（不帶 credentials）對應 as=fetch + anonymous。
   */
  function startEarlyRemote() {
    if (!cc.sys.isBrowser || typeof fetch !== 'function') return;
    try {
      var matches = cc.VERSION.match(/(\d+)\.(\d+)/);
      if (!matches) return;
      var host = 'https://' + window.location.host + '/';
      var remoteName = 'aeon';
      if (globalThis.LobbyData) {
        host = globalThis.LobbyData.cdnHost;
        if (!host) return;
      }
      var ipFirst = /^http(s)?:\/\/([0-9]{1,3}\.){3}[0-9]{1,3}(:[0-9]+)?\/.*?$/;
      if (host.indexOf('localhost') != -1 || ipFirst.test(host)) {
        host = 'https://test-wbgame.jlfafafa1.com/';
        remoteName = 'aeond';
      }
      var remoteUrl = host + remoteName + '/' + matches[1] + '.' + matches[2] + '/web-mobile';
      var versions = fetch(remoteUrl + '/assets/versions.json?t=' + (Date.now() / 600).toFixed(0), {
        cache: 'no-store'
      }).then(function (res) {
        if (!res.ok) throw new Error('versions.json HTTP ' + res.status);
        return res.json();
      });
      globalThis.__aeonEarlyRemote = {
        remoteUrl: remoteUrl,
        versions: versions
      };

      // kind：'module'＝SystemJS 載的（只有跨網域才設 crossOrigin）、'script'＝downloadScript（一律 anonymous）、'fetch'＝XHR
      var preload = function preload(href, kind) {
        var link = document.createElement('link');
        link.rel = 'preload';
        link.as = kind == 'module' ? 'script' : kind;
        link.href = href;
        if (kind != 'module' || link.href.indexOf(location.origin + '/') != 0) {
          link.crossOrigin = 'anonymous';
        }
        document.head.appendChild(link);
      };
      versions.then(function (json) {
        if (json['bundle.js']) {
          // Entry 用 System.import 載 chunks
          preload(remoteUrl + '/src/chunks/bundle.' + json['bundle.js'] + '.js', 'module');
        }
        ['aeon-script', 'aeon-loading'].forEach(function (name) {
          var ver = json[name];
          if (!ver) return;
          preload(remoteUrl + '/assets/' + name + '/config.' + ver + '.json', 'fetch');
          preload(remoteUrl + '/assets/' + name + '/index.' + ver + '.js', 'script');
        });
      })["catch"](function () {
        // 失敗不處理：Entry 拿不到這份會自己照原流程重抓（含重試）
      });
    } catch (e) {
      // 提早載入只是加速，任何例外都不能影響引擎啟動
    }
  }
  return {
    setters: [],
    execute: function () {
      !function (t, e) {
        "object" == (typeof exports === "undefined" ? "undefined" : _typeof(exports)) && "object" == (typeof module === "undefined" ? "undefined" : _typeof(module)) ? module.exports = e() : "function" == typeof define && define.amd ? define("safeAreaInsets", [], e) : "object" == (typeof exports === "undefined" ? "undefined" : _typeof(exports)) ? exports.safeAreaInsets = e() : t.safeAreaInsets = e();
      }("undefined" != typeof self ? self : void 0, function () {
        return function (t) {
          function e(o) {
            if (n[o]) return n[o].exports;
            var r = n[o] = {
              i: o,
              l: !1,
              exports: {}
            };
            return t[o].call(r.exports, r, r.exports, e), r.l = !0, r.exports;
          }
          var n = {};
          return e.m = t, e.c = n, e.d = function (t, n, o) {
            e.o(t, n) || Object.defineProperty(t, n, {
              configurable: !1,
              enumerable: !0,
              get: o
            });
          }, e.n = function (t) {
            var n = t && t.__esModule ? function () {
              return t["default"];
            } : function () {
              return t;
            };
            return e.d(n, "a", n), n;
          }, e.o = function (t, e) {
            return Object.prototype.hasOwnProperty.call(t, e);
          }, e.p = "", e(e.s = 0);
        }([function (t, e, n) {
          "use strict";

          function o() {
            return a = "CSS" in window && "function" == typeof CSS.supports ? CSS.supports("top: env(safe-area-inset-top)") ? "env" : CSS.supports("top: constant(safe-area-inset-top)") ? "constant" : "" : "";
          }
          function r() {
            function t(t, e) {
              var n = t.style;
              Object.keys(e).forEach(function (t) {
                var o = e[t];
                n[t] = o;
              });
            }
            function e(t) {
              t ? r.push(t) : r.forEach(function (t) {
                t();
              });
            }
            function n(n, o) {
              var r = document.createElement("div"),
                f = document.createElement("div"),
                s = document.createElement("div"),
                u = document.createElement("div"),
                p = 1e4,
                l = {
                  position: "absolute",
                  width: "100px",
                  height: "200px",
                  boxSizing: "border-box",
                  overflow: "hidden",
                  paddingBottom: a + "(safe-area-inset-" + o + ")"
                };
              t(r, l), t(f, l), t(s, {
                transition: "0s",
                animation: "none",
                width: "400px",
                height: "400px"
              }), t(u, {
                transition: "0s",
                animation: "none",
                width: "250%",
                height: "250%"
              }), r.appendChild(s), f.appendChild(u), n.appendChild(r), n.appendChild(f), e(function () {
                function t() {
                  this.scrollTop !== (this === r ? e : n) && (r.scrollTop = f.scrollTop = p, e = r.scrollTop, n = f.scrollTop, c(o));
                }
                r.scrollTop = f.scrollTop = p;
                var e = r.scrollTop,
                  n = f.scrollTop;
                r.addEventListener("scroll", t, i), f.addEventListener("scroll", t, i);
              });
              var h = getComputedStyle(r);
              Object.defineProperty(d, o, {
                configurable: !0,
                get: function get() {
                  return parseFloat(h.paddingBottom);
                }
              });
            }
            if (!(a = "string" == typeof a ? a : o())) return void p.forEach(function (t) {
              d[t] = 0;
            });
            var r = [],
              i = !1;
            try {
              var f = Object.defineProperty({}, "passive", {
                get: function get() {
                  i = {
                    passive: !0
                  };
                }
              });
              window.addEventListener("test", null, f);
            } catch (t) {}
            var s = document.createElement("div");
            t(s, {
              position: "absolute",
              left: "0",
              top: "0",
              width: "0",
              height: "0",
              zIndex: "-1",
              overflow: "hidden",
              visibility: "hidden"
            }), p.forEach(function (t) {
              n(s, t);
            }), document.body.appendChild(s), e(), u = !0;
          }
          function i(t) {
            return u || r(), d[t];
          }
          function c(t) {
            l.length || setTimeout(function () {
              var t = {};
              l.forEach(function (e) {
                t[e] = d[e];
              }), l.length = 0, h.forEach(function (e) {
                e(t);
              });
            }, 0), l.push(t);
          }
          function f(t) {
            o() && (u || r(), "function" == typeof t && h.push(t));
          }
          function s(t) {
            var e = h.indexOf(t);
            e >= 0 && h.splice(e, 1);
          }
          var u,
            a,
            p = ["top", "left", "right", "bottom"],
            d = {},
            l = [],
            h = [],
            b = {
              get support() {
                return 0 != ("string" == typeof a ? a : o()).length;
              },
              get top() {
                return i("top");
              },
              get left() {
                return i("left");
              },
              get right() {
                return i("right");
              },
              get bottom() {
                return i("bottom");
              },
              onChange: f,
              offChange: s
            };
          t.exports = b;
        }]);
      });
      // 提早載入遠端公版開關：建置時由 aeon-framework 依啟動場景上 Entry 的 remote / outsourcing 改寫這一行
      // （remote = false 或外包模式寫成 false；讀不到 Entry 維持 true）。勿改這行的寫法，建置 hook 靠 regex 比對替換
      aeonEarlyRemote = true;
      _export("Application", Application = /*#__PURE__*/function () {
        function Application() {
          _classCallCheck(this, Application);
        }
        _createClass(Application, [{
          key: "init",
          value: function init(engine) {
            cc = engine;
          }
        }, {
          key: "start",
          value: function start() {
            // 階段流失率 97：Cocos 引擎(cc.js)下載並執行完成。95→97 = 引擎下載
            // sendEventLog 是 index.ejs 的全域函式(AccountID 固定 -1、demo 不送)；預覽環境沒有它，用 typeof 擋
            if (typeof sendEventLog === 'function') sendEventLog(97);

            // 遠端公版的 versions.json、chunks、aeon-script、aeon-loading 和引擎初始化、主場景載入同時下載
            if (aeonEarlyRemote) {
              startEarlyRemote();
            }

            // 手機上關閉 WEBGL_ANTIALIAS (巨集設定)
            if (cc.sys.isBrowser && cc.sys.isMobile) {
              cc.macro.ENABLE_WEBGL_ANTIALIAS = false;
            }

            // 引擎初始化
            return cc.game.init({
              settingsPath: 'src/settings.fa1c1.json',
              overrideSettings: {
                // 關掉 Cocos 開場 Logo：3.8 引擎的 SplashScreen 只看 totalTime／logo／background、不讀 enabled，
                // 遊戲 repo 建置時若開著 useSplashScreen，settings.json 會帶 totalTime 1000，每次進場空等約 0.3～1 秒
                splashScreen: {
                  enabled: false,
                  totalTime: 0
                }
              },
              debugMode: cc.DebugMode.ERROR
            }).then(function () {
              if (cc.sys.isBrowser) {
                // 調整動態合圖最大數量
                if (cc.sys.isMobile) {
                  cc.dynamicAtlasManager.maxAtlasCount = 2;
                }
                cc.assetManager.downloader.maxConcurrency = 15;
                cc.assetManager.downloader.maxRequestsPerFrame = 64;
              }
              // 階段流失率 98：引擎初始化完成(settings、wasm、internal bundle)。97→98 = 引擎初始化
              if (typeof sendEventLog === 'function') sendEventLog(98);
              cc.game.run();
            });
          }
        }]);
        return Application;
      }());
    }
  };
});