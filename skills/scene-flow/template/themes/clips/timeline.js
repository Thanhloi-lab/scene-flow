      /* clips. Each scene is one generated clip, placed on the recorded time of its anchor word (cues.json).
         HyperFrames seeks every clip to the timeline time, so frames depend on time only. No randomness,
         no real-time API. */

      /* the soft seams, as in cleanui. A slide: the clip that leaves blurs out, the clip that arrives clears.
         A fade: the outgoing clip dissolves, the incoming one appears, with no blur. seam-stamp moves the wrappers
         and sets the hard cuts; this adds only the blur or the opacity. */
      var SLIDES = @@slides@@;
      SLIDES.forEach(function (s) {
        if (s.fade) {
          tl.fromTo(s.exit, { autoAlpha: 1 }, { autoAlpha: 0, duration: s.exDur, ease: "power1.in", immediateRender: false }, s.cut - s.exDur);
          tl.fromTo(s.entry, { autoAlpha: 0 }, { autoAlpha: 1, duration: s.enDur, ease: "power1.out", immediateRender: false }, s.cut);
          return;
        }
        tl.fromTo(s.exit, { filter: "blur(0px)" }, { filter: "blur(" + s.blur + "px)", duration: s.exDur, ease: "power3.in", immediateRender: false }, s.cut - s.exDur);
        tl.fromTo(s.entry, { filter: "blur(" + s.blur + "px)" }, { filter: "blur(0px)", duration: s.enDur, ease: "power4.out", immediateRender: false }, s.cut);
      });

      /* caption band per scene: y 300 (top) or y 980 (mid). The band is set at the scene's start time. */
      var BANDS = @@bands@@;
      BANDS.forEach(function (b) { tl.set(".kc", { top: b[1] }, b[0]); });

      /* callouts from cues.json: [selector, start, end]. A label rises in on its beat and fades out as its hold ends;
         the set at the end keeps it hidden after the exit. */
      var CALLOUTS = @@callouts@@;
      CALLOUTS.forEach(function (c) {
        var d = Math.min(0.25, (c[2] - c[1]) / 3);
        tl.fromTo(c[0], { autoAlpha: 0, y: 16 }, { autoAlpha: 1, y: 0, duration: d, ease: "power2.out", immediateRender: false }, c[1]);
        tl.fromTo(c[0], { autoAlpha: 1 }, { autoAlpha: 0, duration: d, ease: "power1.in", immediateRender: false }, c[2] - d);
        tl.set(c[0], { autoAlpha: 0 }, c[2]);
      });

      tl.set({}, {}, @@end@@);
