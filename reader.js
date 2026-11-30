/* 道可道 · 手机阅读层
 * 目标：单手可读完八十一章——字号/行距/主题可调、进度自动记、屏幕三分翻屏、
 *       左右滑翻章、底部五键工具条、整本目录抽屉。
 * 只依赖文档本身，不改正文任何结构与排版；localStorage 不可用时静默降级。
 */
(function () {
  'use strict';
  if (window.__RZK_READER__) return;
  window.__RZK_READER__ = true;

  var PATH = location.pathname || '/';
  var M = /ch(\d{2})\.html$/.exec(PATH);
  var IS_CH = !!M;
  var CH_NO = IS_CH ? parseInt(M[1], 10) : 0;
  var TOTAL = 81;
  var KEY_UI = 'rzk:ui';
  var KEY_POS = 'rzk:pos:' + PATH;

  function ls(k, v) {
    try { if (v === undefined) { return localStorage.getItem(k); } localStorage.setItem(k, v); } catch (e) { return null; }
  }
  function lsj(k) { try { return JSON.parse(ls(k) || 'null'); } catch (e) { return null; } }

  var ui = lsj(KEY_UI) || {};
  if (!ui.scale) ui.scale = 1;
  if (!ui.lh) ui.lh = 1.98;
  if (!ui.theme) {
    var h = new Date().getHours();
    ui.theme = (h >= 22 || h < 7) ? 'night' : 'paper';
  }
  var SCALES = [0.86, 0.93, 1, 1.08, 1.16, 1.25];

  var root = document.documentElement;
  var HAS_NATIVE_TOC = !!document.getElementById('tocBtn');
  function applyUI(save) {
    root.setAttribute('data-rzk-theme', ui.theme);
    var b = document.getElementById('book') || document.body;
    if (b) {
      b.style.fontSize = (16.5 * ui.scale).toFixed(2) + 'px';
      b.style.lineHeight = ui.lh;
      b.style.maxWidth = ui.narrow ? '34em' : '';
      b.style.marginLeft = ui.narrow ? 'auto' : '';
      b.style.marginRight = ui.narrow ? 'auto' : '';
    }
    if (save) ls(KEY_UI, JSON.stringify(ui));
  }
  applyUI(false);

  // ---------- 章锚点：整本页取 h1/h2 的「第…章」标题 ----------
  function chapterHeads() {
    var out = [], els = document.querySelectorAll('h1,h2,h3');
    for (var i = 0; i < els.length; i++) {
      var e = els[i], id = e.id || '';
      var t = (e.textContent || '').trim();
      if (/^第[一二三四五六七八九十百]+章/.test(t) || /^第[一二三四五六七八九十百]+章/.test(id)) {
        out.push(e);
      }
    }
    return out;
  }
  var HEADS = IS_CH ? [] : chapterHeads();

  // 已读章（单章页用，格子淡显；最多 81 条）
  if (IS_CH) {
    var seen = lsj('rzk:visited') || [];
    if (seen.indexOf(CH_NO) < 0) {
      seen.push(CH_NO);
      if (seen.length > 81) seen = seen.slice(-81);
      ls('rzk:visited', JSON.stringify(seen));
    }
  }
  function isSeen(n) {
    var v = lsj('rzk:visited') || [];
    return v.indexOf(n) >= 0;
  }

  function curHeadIdx() {
    var y = window.pageYOffset + 80, best = 0;
    for (var i = 0; i < HEADS.length; i++) {
      if (HEADS[i].getBoundingClientRect().top + window.pageYOffset <= y) best = i;
    }
    return best;
  }

  // ---------- 跳章 ----------
  function goChapter(delta) {
    if (IS_CH) {
      var n = CH_NO + delta;
      if (n < 1) n = 1; if (n > TOTAL) n = TOTAL;
      if (n === CH_NO) { window.scrollTo(0, 0); return; }
      location.href = 'ch' + String(n).padStart(2, '0') + '.html';
      return;
    }
    var i = curHeadIdx() + delta;
    if (i < 0) i = 0; if (i >= HEADS.length) i = HEADS.length - 1;
    HEADS[i].scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  // ---------- 进度 ----------
  var lastSave = 0;
  function savePos(force) {
    var now = Date.now();
    if (!force && now - lastSave < 400) return;   // 简单节流，不依赖定时器
    lastSave = now;
    var max = document.documentElement.scrollHeight - window.innerHeight;
    var r = max > 0 ? window.pageYOffset / max : 0;
    var id = '', label = '';
    if (IS_CH) {
      label = '第' + CH_NO + '章';
    } else {
      var hd = HEADS[curHeadIdx()];
      if (hd) { id = hd.id || ''; label = (hd.textContent || '').trim().slice(0, 18); }
    }
    ls(KEY_POS, JSON.stringify({ r: r, id: id, y: window.pageYOffset, t: now, label: label }));
  }

  function progress() {
    var max = document.documentElement.scrollHeight - window.innerHeight;
    var r = max > 0 ? (window.pageYOffset / max) : 0;
    progFill.style.width = (r * 100).toFixed(1) + '%';
    if (IS_CH) return;
    var idx = curHeadIdx();
    if (HEADS[idx]) {
      var t = (HEADS[idx].textContent || '').trim();
      var m = /^第(.+?)章/.exec(t);
      if (m) ls('rzk:last-ch', String(idx + 1));
    }
  }

  // ---------- 界面骨架 ----------
  var wrap = document.createElement('div');
  wrap.className = 'rzk-ui';
  function placeUI() { wrap.style.top = window.pageYOffset + 'px'; }
  wrap.innerHTML =
    '<div class="rzk-prog"><i></i></div>' +
    '<div class="rzk-resume" role="button" tabindex="0"></div>' +
    '<div class="rzk-mask"></div>' +
    '<div class="rzk-sheet"><h4><span></span><a href="javascript:;" data-act="close">关闭</a></h4>' +
    '<div class="rzk-body"></div></div>' +
    '<div class="rzk-bar">' +
    '<button data-act="prev">◀<small>上章</small></button>' +
    '<button data-act="toc">☰<small>目录</small></button>' +
    '<button data-act="type">Aa<small>版式</small></button>' +
    '<button data-act="next">▶<small>下章</small></button>' +
    '<button data-act="top">↑<small>顶部</small></button>' +
    '</div>';
  document.body.appendChild(wrap);

  var progFill = wrap.querySelector('.rzk-prog i');
  var bar = wrap.querySelector('.rzk-bar');
  var mask = wrap.querySelector('.rzk-mask');
  var sheet = wrap.querySelector('.rzk-sheet');
  var sheetTitle = sheet.querySelector('h4 span');
  var sheetBody = sheet.querySelector('.rzk-body');
  var resume = wrap.querySelector('.rzk-resume');

  // 底部条：进入即显示，向下滚自动收起，向上滚或停手显示
  var lastY = window.pageYOffset, barOn = true;
  function showBar(v) { barOn = v; bar.classList.toggle('on', v); }
  showBar(true);   // 常显：单手最常按的就是上/下章

  // ---------- 抽屉 ----------
  function openSheet(title) {
    sheetTitle.textContent = title;
    mask.classList.add('on'); sheet.classList.add('on');
  }
  function closeSheet() { mask.classList.remove('on'); sheet.classList.remove('on'); showBar(true); }

  function renderTOC() {
    sheetBody.innerHTML = '';
    var box = document.createElement('div');
    box.className = 'rzk-toc-list';
    var cur = IS_CH ? -1 : curHeadIdx();
    HEADS.forEach(function (h, i) {
      var a = document.createElement('a');
      a.href = 'javascript:;';
      var t = (h.textContent || '').trim();
      var m = /^第(.+?)章/.exec(t);
      a.innerHTML = '<b>' + (i + 1) + '</b>' + (m ? t.slice(m[0].length).replace(/^[｜|]\s*/, '') : t);
      if (i === cur) a.className = 'cur';
      a.onclick = function () { closeSheet(); h.scrollIntoView({ block: 'start' }); };
      box.appendChild(a);
    });
    if (!HEADS.length) {
      var TOC = window.__RZK_TOC;
      if (TOC && TOC.length) {
        // 快捷行：整本 / 上一章 / 本章开头 / 下一章
        var quick = document.createElement('div');
        quick.className = 'rzk-quick';
        [['整本', function () { location.href = '../book/read.html'; }],
         ['上一章', function () { closeSheet(); goChapter(-1); }],
         ['本章开头', function () { closeSheet(); window.scrollTo({ top: 0, behavior: 'smooth' }); }],
         ['下一章', function () { closeSheet(); goChapter(1); }]
        ].forEach(function (it) {
          var b2 = document.createElement('a');
          b2.href = 'javascript:;'; b2.textContent = it[0];
          b2.onclick = function () { it[1](); };
          quick.appendChild(b2);
        });

        // 五卷分组，每卷一行卷头 + 格阵（格内：章号 + 首二字）
        var gridBox = document.createElement('div');
        gridBox.className = 'rzk-grid';
        var vols = {};
        TOC.forEach(function (it) { (vols[it.v] = vols[it.v] || []).push(it); });
        var order = ['根', '动', '生', '落', '还'].concat(Object.keys(vols).filter(function (k) {
          return ['根', '动', '生', '落', '还'].indexOf(k) < 0;
        }));
        order.forEach(function (v) {
          if (!vols[v]) return;
          var h = document.createElement('div');
          h.className = 'rzk-vol-h';
          h.innerHTML = '<span>' + (v || '全书') + '卷</span><small>' + vols[v].length + ' 章</small>';
          gridBox.appendChild(h);
          var row = document.createElement('div');
          row.className = 'rzk-cells';
          vols[v].forEach(function (it) {
            var a = document.createElement('a');
            a.href = 'javascript:;';
            a.className = 'rzk-cell' + (it.n === CH_NO ? ' cur' : '') + (isSeen(it.n) ? ' seen' : '');
            a.innerHTML = '<b>' + it.n + '</b><span>' + it.t.replace(/，.*$/, '').slice(0, 2) + '</span>';
            a.onclick = function () {
              if (it.n === CH_NO) { closeSheet(); return; }
              location.href = 'ch' + String(it.n).padStart(2, '0') + '.html';
            };
            row.appendChild(a);
          });
          gridBox.appendChild(row);
        });
        sheetBody.appendChild(quick);
        sheetBody.appendChild(gridBox);
        box = null;
      } else {
        // 无章目数据时的老兜底：四个去处
        [['本章开头', function () { window.scrollTo({ top: 0, behavior: 'smooth' }); }],
         ['整本目录', function () { location.href = '../book/read.html'; }],
         ['上一章', function () { closeSheet(); goChapter(-1); }],
         ['下一章', function () { closeSheet(); goChapter(1); }]
        ].forEach(function (it) {
          var a = document.createElement('a');
          a.href = 'javascript:;'; a.textContent = it[0];
          a.onclick = function () { closeSheet(); it[1](); };
          box.appendChild(a);
        });
      }
    }
    if (box) sheetBody.appendChild(box);
    openSheet(IS_CH ? ('第 ' + CH_NO + ' 章 · 全书 81 章') : '全书目录');
  }

  function renderType() {
    var dots = [['paper', '#F7F4EE', '#2A2622'], ['night', '#14120F', '#D9D2C6'],
                ['green', '#E9F0E3', '#2F3A2C'], ['ink', '#FFFFFF', '#111111']];
    var h = '';
    h += '<div class="rzk-type">';
    h += '<div class="rzk-row"><span>字号</span><div class="rzk-actions">' +
         '<button class="rzk-btn" data-scale="-1">A−</button>' +
         '<button class="rzk-btn" data-scale="1">A＋</button>' +
         '<span style="align-self:center;font-size:12px;color:var(--muted)">' +
         Math.round(ui.scale * 100) + '%</span></div></div>';
    h += '<div class="rzk-row"><span>行距</span><div class="rzk-actions">' +
         [['紧', 1.75], ['标准', 1.98], ['舒', 2.2]].map(function (x) {
           return '<button class="rzk-btn' + (Math.abs(ui.lh - x[1]) < 0.02 ? ' on' : '') +
                  '" data-lh="' + x[1] + '">' + x[0] + '</button>';
         }).join('') + '</div></div>';
    h += '<div class="rzk-row"><span>配色</span><div class="rzk-actions">' +
         dots.map(function (d) {
           return '<button class="rzk-dot' + (ui.theme === d[0] ? ' on' : '') + '" data-theme="' + d[0] +
                  '" aria-label="' + d[0] + '"><i style="background:' + d[1] + ';border:1px solid ' +
                  d[2] + '"></i></button>';
         }).join('') + '</div></div>';
    h += '<div class="rzk-row"><span>版心</span><div class="rzk-actions">' +
         '<button class="rzk-btn' + (!ui.narrow ? ' on' : '') + '" data-wide="0">随屏</button>' +
         '<button class="rzk-btn' + (ui.narrow ? ' on' : '') + '" data-wide="1">窄栏</button></div></div>';
    h += '<div class="rzk-hint">点屏幕左侧三分之一上翻一屏、右侧三分之一下翻一屏；左右滑动换章。长按可复制原文。</div>';
    h += '</div>';
    sheetBody.innerHTML = h;
    openSheet('版式');

    sheetBody.addEventListener('click', function (ev) {
      var t = ev.target.closest ? ev.target.closest('button') : null;
      if (!t) return;
      var y0 = window.pageYOffset, id = nearestId();
      if (t.hasAttribute('data-scale')) {
        var i = SCALES.indexOf(ui.scale);
        if (i < 0) i = 2;
        i += parseInt(t.getAttribute('data-scale'), 10);
        i = Math.max(0, Math.min(SCALES.length - 1, i));
        ui.scale = SCALES[i];
      } else if (t.hasAttribute('data-lh')) {
        ui.lh = parseFloat(t.getAttribute('data-lh'));
      } else if (t.hasAttribute('data-theme')) {
        ui.theme = t.getAttribute('data-theme');
      } else if (t.hasAttribute('data-wide')) {
        ui.narrow = t.getAttribute('data-wide') === '1';
      }
      applyUI(true);
      var el = id && document.getElementById(id);
      if (el) window.scrollTo(0, el.getBoundingClientRect().top + window.pageYOffset - 8);
      renderTypeRefresh();
    });
  }
  function renderTypeRefresh() {
    // 只刷按钮态，不重建（避免滚动跳动）
    var btns = sheetBody.querySelectorAll('button');
    for (var i = 0; i < btns.length; i++) {
      var b = btns[i];
      if (b.hasAttribute('data-lh')) b.classList.toggle('on', Math.abs(ui.lh - parseFloat(b.getAttribute('data-lh'))) < 0.02);
      if (b.hasAttribute('data-theme')) b.classList.toggle('on', ui.theme === b.getAttribute('data-theme'));
      if (b.hasAttribute('data-wide')) b.classList.toggle('on', (ui.narrow ? '1' : '0') === b.getAttribute('data-wide'));
    }
    var pct = sheetBody.querySelector('.rzk-type span[style*="font-size"]');
    if (pct) pct.textContent = Math.round(ui.scale * 100) + '%';
  }
  function nearestId() {
    if (IS_CH) return '';
    var hd = HEADS[curHeadIdx()];
    return hd ? hd.id : '';
  }

  wrap.addEventListener('click', function (ev) {
    var t = ev.target.closest ? ev.target.closest('[data-act]') : null;
    if (!t) return;
    var act = t.getAttribute('data-act');
    if (act === 'prev') goChapter(-1);
    else if (act === 'next') goChapter(1);
    else if (act === 'toc') {
      var nt = document.getElementById('tocBtn');
      if (nt) { nt.click(); } else { renderTOC(); }
    }
    else if (act === 'type') renderType();
    else if (act === 'top') window.scrollTo({ top: 0, behavior: 'smooth' });
    else if (act === 'close') closeSheet();
  });
  mask.addEventListener('click', closeSheet);

  // ---------- 手势：左右滑换章；三分区点按翻屏 ----------
  var sx = 0, sy = 0, st = 0, moved = false;
  document.addEventListener('touchstart', function (e) {
    if (e.touches.length !== 1) return;
    var tg = e.target;
    if (tg.closest && tg.closest('.rzk-bar,.rzk-sheet,.rzk-mask,.rzk-resume')) return;
    sx = e.touches[0].clientX; sy = e.touches[0].clientY; st = Date.now(); moved = false;
  }, { passive: true });

  document.addEventListener('touchmove', function (e) {
    if (!sx) return;
    var dx = e.touches[0].clientX - sx, dy = e.touches[0].clientY - sy;
    if (Math.abs(dx) > 12 || Math.abs(dy) > 12) moved = true;
  }, { passive: true });

  document.addEventListener('touchend', function (e) {
    if (!sx) return;
    var dx = e.changedTouches[0].clientX - sx, dy = e.changedTouches[0].clientY - sy;
    var dt = Date.now() - st, tgt = e.target;
    var sx0 = sx; sx = 0;
    if (Math.abs(dx) > 70 && Math.abs(dx) > Math.abs(dy) * 1.4 && dt < 700) {
      goChapter(dx < 0 ? 1 : -1);  // 左滑→下一章，右滑→上一章
      return;
    }
    if (moved || dt > 450) return;
    if (tgt.closest && tgt.closest('a,button,.rzk-sheet,.rzk-bar')) return;
    var w = window.innerWidth;
    if (dx * dx + dy * dy > 900) return;
    if (sx0 < w * 0.32) {
      window.scrollBy({ top: -window.innerHeight * 0.82, behavior: 'smooth' });
    } else if (sx0 > w * 0.68) {
      window.scrollBy({ top: window.innerHeight * 0.82, behavior: 'smooth' });
    } else {
      showBar(!barOn);
    }
  }, { passive: true });

  // 桌面键盘（也方便自动化验证）
  document.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowRight') goChapter(1);
    else if (e.key === 'ArrowLeft') goChapter(-1);
    else if (e.key === 'Escape') closeSheet();
  });

  // ---------- 滚动监听 ----------
  var raf = 0;
  window.addEventListener('scroll', function () {
    if (!raf) {
      raf = requestAnimationFrame(function () {
        raf = 0;
        placeUI(); progress(); savePos();
        lastY = window.pageYOffset;
      });
    }
  }, { passive: true });
  window.addEventListener('resize', function () { placeUI(); progress(); });

  // ---------- 继续阅读 ----------
  (function resumeTip() {
    var p = lsj(KEY_POS);
    if (!p || !p.r || p.r < 0.03) return;
    if (Date.now() - (p.t || 0) > 1000 * 3600 * 24 * 45) return;
    var label = p.label ? p.label : (IS_CH ? '上次读到此处' : '上次读到此处');
    resume.textContent = '继续上次 · ' + label + '（' + Math.round(p.r * 100) + '%）';
    resume.classList.add('on');
    var hide = setTimeout(function () { resume.classList.remove('on'); }, 6000);
    resume.addEventListener('click', function () {
      clearTimeout(hide); resume.classList.remove('on');
      if (p.id && document.getElementById(p.id)) {
        document.getElementById(p.id).scrollIntoView({ block: 'start' });
      } else {
        window.scrollTo({ top: (document.documentElement.scrollHeight - window.innerHeight) * p.r, behavior: 'smooth' });
      }
    });
  })();

  if (HAS_NATIVE_TOC) wrap.querySelector('.rzk-prog').style.display = 'none';
  window.addEventListener('beforeunload', function () { savePos(true); });
  document.addEventListener('visibilitychange', function () {
    if (document.visibilityState === 'hidden') savePos(true);
  });
  placeUI(); progress(); savePos(true);
})();
