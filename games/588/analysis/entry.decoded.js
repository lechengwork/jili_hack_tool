
    let progressBar_JiliNew = document.getElementById('progressBar_JiliNew_IN');
    let progressBar_TaDa = document.getElementById('progressBar_TaDa_IN');
    var bodyTag = document.getElementsByTagName('body')[0];
    let tadaImg = document.getElementById('TaDa_gif');
    let JiliNew_gif = document.getElementById('JiliNew_gif');

    let img = {
      logo_cn: "logo_cn.png",
      logo_en: "logo_en.png",
      logo_tw: "logo_tw.png",
      logo_th: "logo_th.png",
      logo_id: "logo_id.png",
      logo_vn: "logo_vn.png",
      logo_mm: "logo_mm.png",
      logo_jp: "logo_jp.png",
      logo_hi: "logo_hi.png",
      logo_ta: "logo_ta.png",
      logo_ms: "logo_ms.png",
      logo_ko: "logo_ko.png",
      logo_bn: "logo_bn.png",
      logo_es: "logo_es.png",
      logo_pt: "logo_pt.png",

      txt1_cn: "txt1_cn.png",
      txt1_en: "txt1_en.png",
      txt1_tw: "txt1_tw.png",
      txt1_th: "txt1_th.png",
      txt1_id: "txt1_id.png",
      txt1_vn: "txt1_vn.png",
      txt1_mm: "txt1_mm.png",
      txt1_jp: "txt1_jp.png",
      txt1_hi: "txt1_hi.png",
      txt1_ta: "txt1_ta.png",
      txt1_ms: "txt1_ms.png",
      txt1_ko: "txt1_ko.png",
      txt1_bn: "txt1_bn.png",
      txt1_es: "txt1_es.png",
      txt1_pt: "txt1_pt.png",

      txt2_cn: "txt2_cn.png",
      txt2_en: "txt2_en.png",
      txt2_tw: "txt2_tw.png",
      txt2_th: "txt2_th.png",
      txt2_id: "txt2_id.png",
      txt2_vn: "txt2_vn.png",
      txt2_mm: "txt2_mm.png",
      txt2_jp: "txt2_jp.png",
      txt2_hi: "txt2_hi.png",
      txt2_ta: "txt2_ta.png",
      txt2_ms: "txt2_ms.png",
      txt2_ko: "txt2_ko.png",
      txt2_bn: "txt2_bn.png",
      txt2_es: "txt2_es.png",
      txt2_pt: "txt2_pt.png",
    };
    let SkinType = {
      JILI: 0,
      TADA: 1,
      ACE_ROYALE: 2,
      JILI_START: 3,
      TADA_CASINO: 4,
      NONE: 5,
      UFA: 6,
    };

    function CheckUFALogo() {
      var url = window.location.href;

      if ((url.search(/\/fg2\//g) != -1) ||
        (url.search(/\/rsx2\//g) != -1) ||
        (url.search(/\/mc2\//g) != -1) ||
        (url.search(/\/c72\//g) != -1) ||
        (url.search(/\/fb\//g) != -1) ||
        (url.search(/\/fullhouse2\//g) != -1)) {
        return true;
      }
      else {
        return false;
      }
    }

    let splash = document.getElementById("splash");
    let jiliNewBlock = document.getElementById('JiliNew');
    let tadaBlock = document.getElementById('TaDa');
    jiliNewBlock.style.display = "none";
    tadaBlock.style.display = "none";

    let rand = Math.floor(Math.random() * 3);
    let api = GetLinkParameterByName('apiId');
    let gs = (GetLinkParameterByName("gs") || GetLinkParameterByName("domain_platform") || "gnidnawcs")
      .split("").reverse().join("");
    let tadaSkin = GetLinkParameterByName("tadaSkin");
    let skin = GetLinkParameterByName("skin");
    let replayData = GetLinkParameterByName("replaydata");
    if(replayData) {
      skin = CheckReplayUrlSkin("skin");
      api = CheckReplayUrlSkin("apiId");
    }

    let progressNow = 0;
    let progressMax = 0;
    let progressSpeed = 1;
    SetProgress = function (progress) {
      progressBar_JiliNew.style.width = `${progress}%`;
      progressBar_TaDa.style.width = `${progress}%`;
    }

    // 建立一個進度條的假表演函數
    window.SetProgressInterval = function (start, end) {
      progressMax = start;
      if (window.progressInterval != undefined) return;
      window.progressInterval = setInterval(() => {
        if (progressNow < progressMax) {
          let progressDiff = progressMax - progressNow;
          if (progressDiff < 4) {
            progressSpeed = 0.05;
          } else if (progressDiff < 7) {
            progressSpeed = 0.2;
          } else if (progressDiff > 15) {
            progressSpeed = 4;
          } else {
            progressSpeed = 1;
          }
          progressNow += progressSpeed;
          if (progressNow >= 100) {
            progressNow = 100;
            clearInterval(window.progressInterval)
            window.progressInterval = undefined
          }
          SetProgress(progressNow);
        }
      }, 17);
    }
    window.SetProgressInterval(10)

    function GetLanguage() {
      let locale;
      var search = location.search.split(/(?:\?|&)/g);
      for (var i = 0; i < search.length; i++) {
        var ln = search[i].split("ln=")[1];
        if (ln) {
          locale = ln.toLowerCase();
          break;
        }
        var lang = search[i].split("lang=")[1];
        if (lang) {
          locale = lang.toLowerCase();
          break;
        }
      }
      if (locale) {
        let str = FormatLang(locale);
        if (str !== "") {
          return str;
        }
      }
      let str = FormatLang(navigator.language);
      if (str !== "") {
        return str;
      }
      return Default_Language;
    }

    let locale = GetLanguage();

    var setting = [691];
    let isShow = true;
    for (var i = 0; i < setting.length; i++) {
      if (api == setting[i]) {
        isShow = false;
        break;
      }
    }
    // if (isShow) {
    jiliNewBlock.style.display = "flex";
    splash.style.backgroundColor = "black";
    splash.style.backgroundImage = "";
    // }
    // else{
    //   jiliBlock.style.display = "flex";
    //   jiliNewBlock.style.display = "none";
    //   splash.style.backgroundImage = "url(gameViewbg_J03.png), url(gameViewbg_J02.png)";
    // }

    tadaBlock.style.display = "none";

    if (api == 4) { // api = 1006 已轉給BMM使用
      // rand = 2;
      // jiliBlock.style.display = "flex";
      // tadaBlock.style.display = "none";
      // splash.style.backgroundImage = "url(gameViewbg_J03.png), url(gameViewbg_J02.png)";
    }
    else if (api == 200 || api == 201 || (skin && skin == SkinType.ACE_ROYALE.toString())) {
      // jiliBlock.style.display = "flex";
      // tadaBlock.style.display = "none";
      // splash.style.backgroundImage = "url(gameViewbg_J03.png), url(gameViewbg_J02.png)";
    }
    else if (api == 301 || (skin && skin == SkinType.TADA_CASINO.toString())) {
      tadaImg.src = "TaDa_APP_apng.png";
      jiliNewBlock.style.display = "none";
      tadaBlock.style.display = "flex";
      splash.style.backgroundColor = "black";
      splash.style.backgroundImage = "";
    }
    else if (((api == 1072 || api == 1003) && CheckUFALogo()) || (skin && skin == SkinType.UFA.toString())) {
      // do nothing
    }
    else if (api == 691) {
      JiliNew_gif.src = img["logo_" + locale];
    }
    else if (api == 20110) {
      // SSS用
      tadaImg.src = "VegasEmpire.png";
      rand = 2;
      jiliNewBlock.style.display = "none";
      tadaBlock.style.display = "flex";
      splash.style.backgroundColor = "black";
      splash.style.backgroundImage = "";
    }
    else if (api >= 20000 && api <= 29999) {
      // SSS用
      JiliNew_gif.src = "JILI_US.png";
    }
    else if (api == 3 || (tadaSkin && tadaSkin === "1") || (skin && (skin == SkinType.TADA.toString() || skin == SkinType.TADA_CASINO.toString()))) {
      // else if (api == 3) {
      tadaImg.src = "TaDa_Logo_APNG_s.png";
      rand = 2;
      jiliNewBlock.style.display = "none";
      tadaBlock.style.display = "flex";
      splash.style.backgroundColor = "black";
      splash.style.backgroundImage = "";
      link.href = 'favicon1.ico';
    }
    else {
      // jiliBlock.style.display = "flex";
      // tadaBlock.style.display = "none";
      // splash.style.backgroundImage = "url(gameViewbg_J03.png), url(gameViewbg_J02.png)";
    }
    // if ( rand === 0 )
    // {
    //   mission.style.display = "block";
    //   same.style.display = "block";
    //   progressBar.style.marginTop = -1 + "%";
    // }
    // else if ( rand === 1 )
    // {
    //   signUp.style.display = "block";
    //   same.style.display = "block";
    //   progressBar.style.marginTop = -1 + "%";
    // }
    // else
    // {
    // }
    // var setting = [6, 8, 15, 16, 691];
    // let isShow = true;
    // for (var i = 0; i < setting.length; i++) {
    //   if (api == setting[i]) {
    //     isShow = false;
    //     break;
    //   }
    // }
    // if (isShow) {
    //   jiliImg.style.display = '';
    // }

    var userAgent = navigator.userAgent || navigator.vendor || window.opera;
    var isMobile = navigator.userAgent.match(/(iPad)|(iPhone)|(iPod)|(android)|(webOS)/i) != null;
    var Default_Language = "cn";

    function FormatLang(str) {
      str = str.toLocaleLowerCase();
      if (str == "en-us" || str == "en") {
        return "en";
      } else if (str == "zh-tw" || str == "tw") {
        return "tw";
      } else if (str == "zh-cn" || str == "cn") {
        return "cn";
      } else if (str == "th-th" || str == "th") {
        return "th";
      } else if (str == "vi-vn" || str == "vn") {
        return "vn";
      } else if (str == "id-id" || str == "id") {
        return "id";
      } else if (str == "my-mm" || str == "mm") {
        return "mm";
      } else if (str == "ja-jp" || str == "jp") {
        return "jp";
      } else if (str == "hi-in" || str == "hi") {
        return "hi";
      } else if (str == "ta-mi" || str == "ta-in" || str == "ta") {
        return "ta";
      } else if (str == "ms-my" || str == "ms") {
        return "ms";
      } else if (str == "ko-kr" || str == "ko") {
        return "ko";
      } else if (str == "bn-in" || str == "bn") {
        return "bn";
      } else if (str == "es-ar" || str == "es") {
        return "es";
      } else if (str == "pt-br" || str == "pt") {
        return "pt";
      } else {
        return "";
      }
    }

    // logo圖載入完成事件
    JiliNew_gif.onload = function (event) {
      // 黑頻結束時間點 Log
      pageLoadTiming.logTime('log952');

      // 延後送LOG時機，避免瀏覽器請求塞車
      pageLoadTiming.calculateDuration(940, 'headStartTime', 'log940');
      pageLoadTiming.calculateDuration(952, 'headStartTime', 'log952');
    };

    document.addEventListener('DOMContentLoaded', function () {
      // HTML 分析完成時間點 Log
      pageLoadTiming.logTime('log950');
      pageLoadTiming.calculateDuration(950, 'headStartTime', 'log950');
    });
  