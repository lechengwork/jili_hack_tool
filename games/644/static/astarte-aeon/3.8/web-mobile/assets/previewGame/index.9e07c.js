System.register("chunks:///previewGame.js",["./rollupPluginModLoBabelHelpers-a807e452.js","cc","./index-34d04b33.js"],(function(){var e,o,n,t,i,a,s,r,l;return{setters:[function(n){e=n._,o=n.a},function(e){n=e.cclegacy,t=e.Node,i=e.Label,a=e._decorator,s=e.Component},function(e){r=e.B,l=e.f}],execute:function(){var c,u,d,m,p,g,h;n._RF.push({},"16394gctgRGEJFPikB+T+Er","mainGame",void 0);var{ccclass:C,property:b}=a;c=C("mainGame"),u=b(t),d=b(i),c((g=e((p=class extends s{constructor(){super(...arguments),o(this,"introNode",g,this),o(this,"introCountDownText",h,this)}start(){this.introNode.active=!0,Aeon.Bus.always(r.CloseLoadingPage,this.closeLoadingPage,this),Aeon.AppController.setCommand(this.onCommand.bind(this)),Aeon.AppController.readyToCloseLoading(!1)}onDestroy(){Aeon.Bus.cancel(r.CloseLoadingPage,this.closeLoadingPage,this)}closeLoadingPage(){var e=3;Aeon.Comm.state.isRotationDisable=!0,Aeon.Timer.perFrame((o=>{this.introCountDownText.string=Aeon.Wallet.FormatCoinNum(e,!0,2),(e-=o.dt)<=0&&(this.introNode.active=!1,Aeon.AppController.firstInGameIdle(),Aeon.Comm.state.isRotationDisable=!1,o.shutdown())}))}onCommand(e,o){switch(e){case l.info:console.log("info",o);break;case l.spin:console.log("spin",o)}}}).prototype,"introNode",[u],{configurable:!0,enumerable:!0,writable:!0,initializer:function(){return null}}),h=e(p.prototype,"introCountDownText",[d],{configurable:!0,enumerable:!0,writable:!0,initializer:function(){return null}}),m=p));n._RF.pop()}}}));

(function(r) {
  r('virtual:///prerequisite-imports/previewGame', 'chunks:///previewGame.js'); 
})(function(mid, cid) {
    System.register(mid, [cid], function (_export, _context) {
    return {
        setters: [function(_m) {
            var _exportObj = {};

            for (var _key in _m) {
              if (_key !== "default" && _key !== "__esModule") _exportObj[_key] = _m[_key];
            }
      
            _export(_exportObj);
        }],
        execute: function () { }
    };
    });
});