      /* stickman. Every beat time below is a recorded anchor word (cues.json), filled in by build.py.
         Motion is a pure function of the timeline time: no real-time CSS animation, no randomness.
         The kit draws every [data-art] slot once, before any tween reads its size. */
      SK.fill(document);

      /* the soft seams, as in cleanui. A slide: the card that leaves blurs out, the card that arrives clears.
         A fade: the outgoing card dissolves, the incoming one appears, with no blur. seam-stamp moves the cards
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

      /* hook: the man stands, the dark phone pops in on its word, then lights up */
      pop("#hook-phone", @@t:hook-phone@@, 0.5);
      tl.set("#hook-phone-lit", { autoAlpha: 0 }, 0);
      tl.to("#hook-phone-lit", { autoAlpha: 1, duration: 0.15, ease: "none" }, @@t:hook-lit@@);

      /* eyes: the eyes open on their word, then look down at the lit phone */
      tl.set("#eyes-down", { autoAlpha: 0 }, 0);
      tl.fromTo("#eyes-pair", { scaleY: 0.1, transformOrigin: "50% 50%" }, { scaleY: 1, duration: 0.25, ease: "power2.out" }, @@t:eyes-open@@);
      var tEyesLook = @@t:eyes-look@@;
      tl.set("#eyes-pair", { autoAlpha: 0 }, tEyesLook);
      tl.set("#eyes-down", { autoAlpha: 1 }, tEyesLook);
      bump("#eyes-phone", tEyesLook, 1.06);

      /* reach: the hand slides in from the left on its word, then the cup bumps when the hand meets it */
      tl.fromTo("#reach-hand", { x: -420 }, { x: 0, duration: 0.6, ease: "power3.out" }, @@t:reach-hand@@);
      bump("#reach-cup", @@t:reach-cup@@, 1.08);

      /* dog: the dog jumps in an arc on its word, then the lap pose replaces it as it lands */
      tl.set("#dog-lap", { autoAlpha: 0 }, 0);
      var tDogJump = @@t:dog-jump@@, tDogLand = @@t:dog-land@@;
      tl.fromTo("#dog-air", { x: -520, y: 260, rotation: -12 }, { x: 0, y: 0, rotation: 0, duration: 0.45, ease: "power2.out" }, tDogJump);
      tl.set("#dog-air", { autoAlpha: 0 }, tDogLand);
      tl.set("#dog-lap", { autoAlpha: 1 }, tDogLand);
      bump("#dog-lap", tDogLand, 1.05);

      /* calm: the phone fades back on its word, then the reading man settles with a small bump */
      tl.to("#calm-phone", { autoAlpha: 0.3, duration: 0.3, ease: "power1.out" }, @@t:calm-book@@);
      bump("#calm-read", @@t:calm-smile@@, 1.04);

      tl.set({}, {}, @@end@@);
