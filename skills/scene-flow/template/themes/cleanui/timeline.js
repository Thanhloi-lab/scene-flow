      /* cleanui. Every beat time below is a recorded anchor word (cues.json), filled in by build.py.
         Motion is a pure function of the timeline time: no real-time CSS animation, no randomness. */

      /* the soft seams. A slide: the card that leaves blurs out in 0.20 s, the card that arrives clears in 0.47 s.
         A fade: the outgoing card dissolves in 0.23 s, the incoming one in 0.27 s, with no blur. seam-stamp moves
         the cards and sets the hard cuts; this adds only the blur or the opacity. */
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

      /* media cards (cues.json "media"): on its scene's start, a card slides in from the right, tilted and blurred,
         and settles in 0.53 s. The seam blurs it out with its scene. */
      var MEDIA = @@media@@;
      MEDIA.forEach(function (m) {
        tl.fromTo(m[0], { x: 260, rotation: 6, scale: 1.06, filter: "blur(10px)", transformOrigin: "50% 50%" },
                        { x: 0, rotation: 0, scale: 1, filter: "blur(0px)", transformOrigin: "50% 50%", duration: 0.53,
                          ease: "power3.out", immediateRender: false }, m[1]);
      });

      /* hook: a ray overlay opens behind the marks, the two marks pop in on their words */
      var tHookRadial = @@t:hook-radial@@;
      tl.fromTo("#hook-radial", { opacity: 0, scale: 0.6, transformOrigin: "50% 50%" },
                                { opacity: 1, scale: 1, duration: 0.2, ease: "power2.out" }, tHookRadial);
      tl.to("#hook-radial", { opacity: 0, duration: 0.3, ease: "power1.in" }, tHookRadial + 0.2);
      pop("#hook-claude", @@t:hook-claude@@, 0.5);
      pop("#hook-gpt", @@t:hook-gpt@@, 0.5);
      show("#hook-claude-name", @@t:hook-claude@@, 0.4, 16);
      show("#hook-gpt-name", @@t:hook-gpt@@, 0.4, 16);

      /* chapter openers: the short title shows on its word, the teal mascot pops on its word,
         and a starburst of another size and angle pops with each */
      show("#ch1-title", @@t:ch1-title@@, 0.4, 24);
      pop("#ch1-mascot", @@t:ch1-mascot@@, 0.5);
      pop("#ch1-burst", @@t:ch1-burst@@, 0.5);
      show("#ch2-title", @@t:ch2-title@@, 0.4, 24);
      pop("#ch2-mascot", @@t:ch2-mascot@@, 0.5);
      pop("#ch2-burst", @@t:ch2-burst@@, 0.5);

      /* draft: the send button presses on its word */
      bump("#draft-send", @@t:draft-send@@, 0.86);

      /* checklist: the chip for the named check pops in */
      pop("#check-logic", @@t:check-chip@@, 0.45);

      /* pick: the chosen tile grows, the other fades. A number callout on a starburst, then a label pill
         joined to it by a dashed leader that draws in 0.43 s from its start dot to the callout */
      bump("#pick-claude", @@t:pick-pick@@, 1.08);
      tl.to("#pick-gpt", { autoAlpha: 0.35, duration: 0.3, ease: "power1.out" }, @@t:pick-pick@@);
      var tPickNumber = @@t:pick-number@@;
      pop("#pick-burst", tPickNumber, 0.5);
      pop("#pick-number", tPickNumber, 0.5);
      var tPickLeader = @@t:pick-leader@@;
      tl.fromTo("#pick-leader", { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.1, ease: "none" }, tPickLeader);
      tl.fromTo("#pick-draw", { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 0.43, ease: "power2.out" }, tPickLeader);
      pop("#pick-label", tPickLeader, 0.4, 0.8);

      /* done: the file tile pops on its word, the download glyph turns its dashed ring, the terminal slides in
         from the left with a blur on its word */
      pop("#done-file", @@t:done-file@@, 0.5);
      var tDoneGlyph = @@t:done-glyph@@;
      pop("#done-glyph", tDoneGlyph, 0.5);
      tl.fromTo("#done-glyph circle", { strokeDashoffset: 0 }, { strokeDashoffset: -38, duration: 0.8, ease: "none" }, tDoneGlyph);
      tl.fromTo("#done-term", { xPercent: -110, autoAlpha: 0, filter: "blur(8px)" },
                              { xPercent: 0, autoAlpha: 1, filter: "blur(0px)", duration: 0.53, ease: "power3.out" }, @@t:done-term@@);

      /* ask: the chrome sphere pops in on its word, the send button presses on its word */
      pop("#ask-sphere", @@t:ask-sphere@@, 0.6, 0.6);
      bump("#ask-send", @@t:ask-send@@, 0.86);

      tl.set({}, {}, @@end@@);
