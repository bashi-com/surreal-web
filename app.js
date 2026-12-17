/* SURREAL — surreal.bashicom.org の動き
   - ヘッダーの背景切り替え
   - スクロールで要素をフェードイン
   - 短いループ動画: 画面に入ったものだけ再生
   - ギャラリーの拡大表示 */
(function () {
  'use strict';

  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ==========================================================
     ヘッダー: 少しスクロールしたら背景を付ける
     ========================================================== */
  var header = document.querySelector('[data-header]');
  function updateHeader() {
    header.classList.toggle('is-scrolled', window.scrollY > 40);
  }
  updateHeader();
  window.addEventListener('scroll', updateHeader, { passive: true });

  /* ==========================================================
     スクロールでフェードイン
     ========================================================== */
  var revealTargets = document.querySelectorAll('[data-reveal]');
  if ('IntersectionObserver' in window && !reduceMotion) {
    var revealIO = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) {
          e.target.classList.add('is-in');
          revealIO.unobserve(e.target);
        }
      });
    }, { rootMargin: '0px 0px -8% 0px' });
    revealTargets.forEach(function (el) { revealIO.observe(el); });
  } else {
    revealTargets.forEach(function (el) { el.classList.add('is-in'); });
  }

  /* ==========================================================
     ループ動画: 画面に半分以上入ったら再生、外れたら停止
     （利用者が一時停止したものは自動で再生し直さない）
     ========================================================== */
  function setupInviewVideo(video) {
    var toggle = video.parentNode.querySelector('[data-video-toggle]');
    var userPaused = reduceMotion;

    function syncButton() {
      if (!toggle) return;
      var paused = video.paused;
      toggle.classList.toggle('is-paused', paused);
      toggle.setAttribute('aria-label', paused ? '再生' : '一時停止');
    }
    video.addEventListener('play', syncButton);
    video.addEventListener('pause', syncButton);
    syncButton();

    if (toggle) {
      toggle.addEventListener('click', function () {
        if (video.paused) {
          userPaused = false;
          video.play().catch(function () {});
        } else {
          userPaused = true;
          video.pause();
        }
      });
    }

    if (!('IntersectionObserver' in window)) return;
    new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting && !userPaused) {
          video.play().catch(function () {});
        } else if (!e.isIntersecting) {
          video.pause();
        }
      });
    }, { threshold: 0.5 }).observe(video);
  }
  document.querySelectorAll('[data-inview-video]').forEach(setupInviewVideo);

  /* ==========================================================
     ギャラリーの拡大表示（<dialog> を使う。前後の画像へ移動できる）
     ========================================================== */
  var dialog = document.querySelector('[data-lightbox-dialog]');
  var shots = Array.prototype.slice.call(document.querySelectorAll('[data-lightbox]'));
  if (dialog && typeof dialog.showModal === 'function' && shots.length) {
    var lbImg = dialog.querySelector('[data-lightbox-img]');
    var lbCap = dialog.querySelector('[data-lightbox-caption]');
    var current = 0;

    // n 番目の画像を表示する（端まで行ったら反対側へ回り込む）
    function show(n) {
      current = (n + shots.length) % shots.length;
      var a = shots[current];
      lbImg.src = a.getAttribute('href');
      lbImg.alt = a.querySelector('img').alt;
      lbCap.textContent = a.getAttribute('data-caption');
    }

    shots.forEach(function (a, n) {
      a.addEventListener('click', function (e) {
        e.preventDefault();
        show(n);
        dialog.showModal();
      });
    });

    dialog.querySelector('[data-lightbox-close]').addEventListener('click', function () { dialog.close(); });
    dialog.querySelector('[data-lightbox-prev]').addEventListener('click', function () { show(current - 1); });
    dialog.querySelector('[data-lightbox-next]').addEventListener('click', function () { show(current + 1); });

    // 画像の外側（背景）をクリックしたら閉じる
    dialog.addEventListener('click', function (e) {
      if (e.target === dialog || e.target.classList.contains('lightbox-figure')) dialog.close();
    });

    // 左右キーで前後へ（Esc で閉じるのは dialog の標準動作）
    dialog.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowLeft') show(current - 1);
      if (e.key === 'ArrowRight') show(current + 1);
    });

    // 閉じたら、開く前に選んでいた画像へフォーカスを戻す
    dialog.addEventListener('close', function () { shots[current].focus(); });
  }
})();
