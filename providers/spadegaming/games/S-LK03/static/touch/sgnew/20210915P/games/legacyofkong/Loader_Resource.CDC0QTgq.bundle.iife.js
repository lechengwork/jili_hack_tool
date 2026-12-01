;
(function() {
  "use strict";
  const r_024357ab_0 = "assets/intro_zh_CN.18d2e044.jpg";
  const r_024357ab_1 = "assets/intro_en_US.30bb5924.jpg";
  const r_024357ab_2 = "assets/intro_th_TH.83176da7.jpg";
  const r_024357ab_3 = "assets/intro_id_ID.cb2482a2.jpg";
  const r_024357ab_4 = "assets/intro_vi_VN.21a7d115.jpg";
  const r_024357ab_5 = "assets/intro_ja_JP.0f4743e6.jpg";
  const r_024357ab_6 = "assets/intro_ko_KR.1d719da2.jpg";
  const r_024357ab_7 = "assets/intro_ru_RU.f6a56e46.jpg";
  const r_024357ab_8 = "assets/intro_tr_TR.3c19d75d.jpg";
  const r_024357ab_9 = "assets/intro_es_ES.d1ae16bb.jpg";
  const r_024357ab_10 = "assets/intro_fr_FR.a5217a89.jpg";
  const r_024357ab_11 = "assets/intro_pt_PT.72f08283.jpg";
  const r_024357ab_12 = "assets/intro_hi_HI.1c7ac9a3.jpg";
  const r_024357ab_13 = "assets/intro_bn_BN.fb0f2f52.jpg";
  const r_024357ab_14 = "assets/intro_ro_RO.fa567356.jpg";
  const r_024357ab_15 = "assets/intro_it_IT.151a06f5.jpg";
  const r_024357ab_16 = "assets/intro_p_zh_CN.25750be2.jpg";
  const r_024357ab_17 = "assets/intro_p_en_US.8648e45c.jpg";
  const r_024357ab_18 = "assets/intro_p_th_TH.c2a73b1b.jpg";
  const r_024357ab_19 = "assets/intro_p_id_ID.0e777ef2.jpg";
  const r_024357ab_20 = "assets/intro_p_vi_VN.8ced93f0.jpg";
  const r_024357ab_21 = "assets/intro_p_ja_JP.02d9af87.jpg";
  const r_024357ab_22 = "assets/intro_p_ko_KR.f9dccbb7.jpg";
  const r_024357ab_23 = "assets/intro_p_ru_RU.0b7b323b.jpg";
  const r_024357ab_24 = "assets/intro_p_tr_TR.ccdc8013.jpg";
  const r_024357ab_25 = "assets/intro_p_es_ES.204134d7.jpg";
  const r_024357ab_26 = "assets/intro_p_fr_FR.c3afc55e.jpg";
  const r_024357ab_27 = "assets/intro_p_pt_PT.12b31025.jpg";
  const r_024357ab_28 = "assets/intro_p_hi_HI.35ff7808.jpg";
  const r_024357ab_29 = "assets/intro_p_bn_BN.b1444b06.jpg";
  const r_024357ab_30 = "assets/intro_p_ro_RO.36d1e761.jpg";
  const r_024357ab_31 = "assets/intro_p_it_IT.e1e27f54.jpg";
  var projectVersion = typeof __ProjectVersion__ !== "undefined" ? __ProjectVersion__ : "2024.11.16.16.08";
  function getGameIntroUrl() {
    var intro = { zh_CN: r_024357ab_0, en_US: r_024357ab_1, th_TH: r_024357ab_2, id_ID: r_024357ab_3, vi_VN: r_024357ab_4, ja_JP: r_024357ab_5, ko_KR: r_024357ab_6, ru_RU: r_024357ab_7, tr_TR: r_024357ab_8, es_ES: r_024357ab_9, fr_FR: r_024357ab_10, pt_PT: r_024357ab_11, hi_HI: r_024357ab_12, bn_BN: r_024357ab_13, ro_RO: r_024357ab_14, it_IT: r_024357ab_15 }[spade.content.language] || { zh_CN: r_024357ab_0, en_US: r_024357ab_1, th_TH: r_024357ab_2, id_ID: r_024357ab_3, vi_VN: r_024357ab_4, ja_JP: r_024357ab_5, ko_KR: r_024357ab_6, ru_RU: r_024357ab_7, tr_TR: r_024357ab_8, es_ES: r_024357ab_9, fr_FR: r_024357ab_10, pt_PT: r_024357ab_11, hi_HI: r_024357ab_12, bn_BN: r_024357ab_13, ro_RO: r_024357ab_14, it_IT: r_024357ab_15 }["en_US"];
    var intro_p = { zh_CN: r_024357ab_16, en_US: r_024357ab_17, th_TH: r_024357ab_18, id_ID: r_024357ab_19, vi_VN: r_024357ab_20, ja_JP: r_024357ab_21, ko_KR: r_024357ab_22, ru_RU: r_024357ab_23, tr_TR: r_024357ab_24, es_ES: r_024357ab_25, fr_FR: r_024357ab_26, pt_PT: r_024357ab_27, hi_HI: r_024357ab_28, bn_BN: r_024357ab_29, ro_RO: r_024357ab_30, it_IT: r_024357ab_31 }[spade.content.language] || { zh_CN: r_024357ab_16, en_US: r_024357ab_17, th_TH: r_024357ab_18, id_ID: r_024357ab_19, vi_VN: r_024357ab_20, ja_JP: r_024357ab_21, ko_KR: r_024357ab_22, ru_RU: r_024357ab_23, tr_TR: r_024357ab_24, es_ES: r_024357ab_25, fr_FR: r_024357ab_26, pt_PT: r_024357ab_27, hi_HI: r_024357ab_28, bn_BN: r_024357ab_29, ro_RO: r_024357ab_30, it_IT: r_024357ab_31 }["en_US"];
    var intro_social = {}[spade.content.language] || {}["en_US"];
    var intro_p_social = {}[spade.content.language] || {}["en_US"];
    return {
      intro,
      intro_p,
      intro_social,
      intro_p_social
    };
  }
  window.projectVersion = projectVersion;
  window.getGameIntroUrl = getGameIntroUrl;
})();
