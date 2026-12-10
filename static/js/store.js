function toPersianDigits(value) {
  const map = '۰۱۲۳۴۵۶۷۸۹';
  return String(value).replace(/\d/g, (d) => map[Number(d)]);
}

document.addEventListener('DOMContentLoaded', () => {
  const menuBtn = document.querySelector('[data-menu-toggle]');
  const drawer = document.querySelector('[data-mobile-drawer]');

  if (menuBtn && drawer) {
    menuBtn.addEventListener('click', () => {
      const isOpen = drawer.classList.toggle('open');
      menuBtn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    });
  }

  document.querySelectorAll('[data-product-gallery]').forEach((gallery) => {
    const mainImg = gallery.querySelector('[data-gallery-main]');
    const captionEl = gallery.querySelector('[data-gallery-caption]');
    const counterEl = gallery.querySelector('[data-gallery-counter]');
    const stageEl = gallery.querySelector('[data-gallery-stage]');
    const thumbs = Array.from(gallery.querySelectorAll('[data-gallery-thumb]'));
    const prevBtn = gallery.querySelector('[data-gallery-prev]');
    const nextBtn = gallery.querySelector('[data-gallery-next]');

    if (!mainImg || thumbs.length === 0) {
      return;
    }

    let currentIndex = 0;

    function setActive(index) {
      const total = thumbs.length;
      currentIndex = ((index % total) + total) % total;
      const btn = thumbs[currentIndex];
      mainImg.src = btn.dataset.src;
      mainImg.alt = btn.dataset.alt || '';
      if (captionEl && btn.dataset.caption) {
        captionEl.textContent = btn.dataset.caption;
      }
      if (counterEl) {
        counterEl.textContent = `${toPersianDigits(currentIndex + 1)} / ${toPersianDigits(total)}`;
      }
      thumbs.forEach((thumb, idx) => {
        thumb.classList.toggle('is-active', idx === currentIndex);
      });
      btn.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
    }

    thumbs.forEach((btn, idx) => {
      btn.addEventListener('click', () => setActive(idx));
    });

    if (prevBtn) {
      prevBtn.addEventListener('click', () => setActive(currentIndex - 1));
    }
    if (nextBtn) {
      nextBtn.addEventListener('click', () => setActive(currentIndex + 1));
    }

    if (stageEl && thumbs.length > 1) {
      let touchStartX = 0;
      stageEl.addEventListener(
        'touchstart',
        (e) => {
          touchStartX = e.changedTouches[0].clientX;
        },
        { passive: true },
      );
      stageEl.addEventListener(
        'touchend',
        (e) => {
          const deltaX = e.changedTouches[0].clientX - touchStartX;
          if (Math.abs(deltaX) > 36) {
            if (deltaX > 0) {
              setActive(currentIndex - 1);
            } else {
              setActive(currentIndex + 1);
            }
          }
        },
        { passive: true },
      );
    }
  });

  document.querySelectorAll('[data-hero-slider]').forEach((slider) => {
    const slides = Array.from(slider.querySelectorAll('[data-hero-slide]'));
    if (slides.length <= 1) {
      return;
    }

    let activeSlide = 0;

    function showSlide(index) {
      activeSlide = ((index % slides.length) + slides.length) % slides.length;
      slides.forEach((slide, idx) => {
        slide.classList.toggle('is-hidden', idx !== activeSlide);
        slide.querySelectorAll('[data-hero-dot]').forEach((dot) => {
          dot.classList.toggle('active', Number(dot.dataset.heroDot) === activeSlide);
        });
      });
    }

    slider.querySelectorAll('[data-hero-dot]').forEach((dot) => {
      dot.addEventListener('click', () => {
        showSlide(Number(dot.dataset.heroDot));
      });
    });

    let touchStartX = 0;
    slider.addEventListener(
      'touchstart',
      (e) => {
        touchStartX = e.changedTouches[0].clientX;
      },
      { passive: true },
    );
    slider.addEventListener(
      'touchend',
      (e) => {
        const deltaX = e.changedTouches[0].clientX - touchStartX;
        if (Math.abs(deltaX) > 40) {
          showSlide(deltaX > 0 ? activeSlide - 1 : activeSlide + 1);
        }
      },
      { passive: true },
    );
  });

  document.querySelectorAll('[data-sort-dropdown]').forEach((dropdown) => {
    const trigger = dropdown.querySelector('[data-sort-trigger]');
    const labelEl = dropdown.querySelector('[data-sort-label]');
    const hiddenInput = dropdown.parentElement.querySelector('[data-sort-input]');
    const options = Array.from(dropdown.querySelectorAll('[data-sort-option]'));

    if (!trigger) {
      return;
    }

    function setOpen(open) {
      dropdown.classList.toggle('is-open', open);
      trigger.setAttribute('aria-expanded', open ? 'true' : 'false');
    }

    trigger.addEventListener('click', (e) => {
      e.stopPropagation();
      const willOpen = !dropdown.classList.contains('is-open');
      document.querySelectorAll('[data-sort-dropdown].is-open').forEach((other) => {
        if (other !== dropdown) {
          other.classList.remove('is-open');
        }
      });
      setOpen(willOpen);
    });

    options.forEach((opt) => {
      opt.addEventListener('click', () => {
        if (hiddenInput) {
          hiddenInput.value = opt.dataset.sortOption;
        }
        if (labelEl) {
          const title = opt.querySelector('strong');
          if (title) {
            labelEl.textContent = title.textContent;
          }
        }
        setOpen(false);
      });
    });

    document.addEventListener('click', (e) => {
      if (!dropdown.contains(e.target)) {
        setOpen(false);
      }
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        setOpen(false);
      }
    });
  });

  // Instagram-Style Story Highlights Viewer
  const storyDataEl = document.getElementById('story-highlights-data');
  const storyModal = document.querySelector('[data-story-modal]');

  if (storyDataEl && storyModal) {
    const highlights = JSON.parse(storyDataEl.textContent || '[]');
    const triggers = Array.from(document.querySelectorAll('[data-story-highlight]'));
    const progressWrap = storyModal.querySelector('[data-story-progress]');
    const avatarEl = storyModal.querySelector('[data-story-avatar]');
    const titleEl = storyModal.querySelector('[data-story-title]');
    const counterEl = storyModal.querySelector('[data-story-counter]');
    const imgEl = storyModal.querySelector('[data-story-img]');
    const videoEl = storyModal.querySelector('[data-story-video]');
    const captionEl = storyModal.querySelector('[data-story-caption]');
    const muteBtn = storyModal.querySelector('[data-story-mute]');
    const pauseBtn = storyModal.querySelector('[data-story-pause]');
    const stageEl = storyModal.querySelector('[data-story-stage]');

    let activeHighlightIdx = 0;
    let activeStoryIdx = 0;
    let isPaused = false;
    let isMuted = true;
    let rafId = null;
    let elapsedMs = 0;
    let lastTick = 0;
    let currentDurationMs = 5000;
    let progressFills = [];

    function stopTimers() {
      if (rafId) {
        cancelAnimationFrame(rafId);
        rafId = null;
      }
      if (videoEl) {
        videoEl.hidden = true;
        videoEl.pause();
        videoEl.removeAttribute('src');
        videoEl.load();
      }
      if (imgEl) {
        imgEl.hidden = true;
        imgEl.removeAttribute('src');
      }
    }

    function closeStoryModal() {
      stopTimers();
      storyModal.hidden = true;
      document.body.style.overflow = '';
    }

    function updateProgressUI(percent) {
      progressFills.forEach((fill, idx) => {
        if (idx < activeStoryIdx) {
          fill.style.width = '100%';
        } else if (idx > activeStoryIdx) {
          fill.style.width = '0%';
        } else {
          fill.style.width = `${Math.min(100, Math.max(0, percent))}%`;
        }
      });
    }

    function goNextStory() {
      const highlight = highlights[activeHighlightIdx];
      if (!highlight) {
        closeStoryModal();
        return;
      }
      if (activeStoryIdx + 1 < highlight.stories.length) {
        openStory(activeHighlightIdx, activeStoryIdx + 1);
      } else if (activeHighlightIdx + 1 < highlights.length) {
        openStory(activeHighlightIdx + 1, 0);
      } else {
        closeStoryModal();
      }
    }

    function goPrevStory() {
      if (activeStoryIdx > 0) {
        openStory(activeHighlightIdx, activeStoryIdx - 1);
      } else if (activeHighlightIdx > 0) {
        const prevHighlight = highlights[activeHighlightIdx - 1];
        openStory(activeHighlightIdx - 1, Math.max(0, prevHighlight.stories.length - 1));
      } else {
        openStory(0, 0);
      }
    }

    function tickImage(now) {
      if (!isPaused) {
        elapsedMs += now - lastTick;
        const pct = (elapsedMs / currentDurationMs) * 100;
        updateProgressUI(pct);
        if (elapsedMs >= currentDurationMs) {
          goNextStory();
          return;
        }
      }
      lastTick = now;
      rafId = requestAnimationFrame(tickImage);
    }

    function buildProgressBars(count) {
      progressWrap.innerHTML = '';
      progressFills = [];
      for (let i = 0; i < count; i += 1) {
        const track = document.createElement('div');
        track.className = 'story-progress-track';
        const fill = document.createElement('div');
        fill.className = 'story-progress-fill';
        track.appendChild(fill);
        progressWrap.appendChild(track);
        progressFills.push(fill);
      }
    }

    function openStory(hIdx, sIdx) {
      const highlight = highlights[hIdx];
      if (!highlight || !highlight.stories || highlight.stories.length === 0) {
        closeStoryModal();
        return;
      }

      stopTimers();
      activeHighlightIdx = hIdx;
      activeStoryIdx = sIdx;
      isPaused = false;
      if (pauseBtn) {
        pauseBtn.textContent = '❚❚';
      }

      const story = highlight.stories[sIdx];
      buildProgressBars(highlight.stories.length);
      updateProgressUI(0);

      if (avatarEl) {
        avatarEl.src = highlight.background_url;
        avatarEl.alt = highlight.title;
      }
      if (titleEl) {
        titleEl.textContent = highlight.title;
      }
      if (counterEl) {
        counterEl.textContent = `${toPersianDigits(sIdx + 1)} / ${toPersianDigits(highlight.stories.length)}`;
      }
      if (captionEl) {
        if (story.caption) {
          captionEl.textContent = story.caption;
          captionEl.hidden = false;
        } else {
          captionEl.textContent = '';
          captionEl.hidden = true;
        }
      }

      storyModal.hidden = false;
      document.body.style.overflow = 'hidden';

      if (story.media_type === 'video' && videoEl) {
        imgEl.hidden = true;
        videoEl.hidden = false;
        if (muteBtn) {
          muteBtn.hidden = false;
          muteBtn.textContent = isMuted ? '🔇' : '🔊';
        }
        videoEl.muted = isMuted;
        videoEl.src = story.media_url;
        videoEl.currentTime = 0;
        const playPromise = videoEl.play();
        if (playPromise && typeof playPromise.catch === 'function') {
          playPromise.catch(() => {});
        }
      } else {
        if (videoEl) {
          videoEl.hidden = true;
        }
        if (muteBtn) {
          muteBtn.hidden = true;
        }
        imgEl.hidden = false;
        imgEl.src = story.media_url;
        imgEl.alt = story.caption || highlight.title;
        currentDurationMs = Math.max(2, Number(story.duration || 5)) * 1000;
        elapsedMs = 0;
        lastTick = performance.now();
        rafId = requestAnimationFrame(tickImage);
      }
    }

    if (videoEl) {
      videoEl.addEventListener('timeupdate', () => {
        if (!videoEl.hidden && Number.isFinite(videoEl.duration) && videoEl.duration > 0) {
          updateProgressUI((videoEl.currentTime / videoEl.duration) * 100);
        }
      });
      videoEl.addEventListener('ended', () => {
        if (!videoEl.hidden) {
          goNextStory();
        }
      });
    }

    triggers.forEach((btn) => {
      btn.addEventListener('click', () => {
        openStory(Number(btn.dataset.storyHighlight), 0);
      });
    });

    storyModal.querySelectorAll('[data-story-close]').forEach((btn) => {
      btn.addEventListener('click', closeStoryModal);
    });

    storyModal.querySelectorAll('[data-story-next]').forEach((btn) => {
      btn.addEventListener('click', goNextStory);
    });

    storyModal.querySelectorAll('[data-story-prev]').forEach((btn) => {
      btn.addEventListener('click', goPrevStory);
    });

    if (pauseBtn) {
      pauseBtn.addEventListener('click', () => {
        isPaused = !isPaused;
        pauseBtn.textContent = isPaused ? '▶' : '❚❚';
        if (videoEl && !videoEl.hidden) {
          if (isPaused) {
            videoEl.pause();
          } else {
            videoEl.play().catch(() => {});
          }
        }
      });
    }

    if (muteBtn && videoEl) {
      muteBtn.addEventListener('click', () => {
        isMuted = !isMuted;
        videoEl.muted = isMuted;
        muteBtn.textContent = isMuted ? '🔇' : '🔊';
      });
    }

    if (stageEl) {
      let touchStartX = 0;
      let touchStartY = 0;
      stageEl.addEventListener(
        'touchstart',
        (e) => {
          touchStartX = e.changedTouches[0].clientX;
          touchStartY = e.changedTouches[0].clientY;
        },
        { passive: true },
      );
      stageEl.addEventListener(
        'touchend',
        (e) => {
          const dx = e.changedTouches[0].clientX - touchStartX;
          const dy = e.changedTouches[0].clientY - touchStartY;
          if (dy > 75 && Math.abs(dy) > Math.abs(dx)) {
            closeStoryModal();
          } else if (Math.abs(dx) > 45) {
            if (dx > 0) {
              goPrevStory();
            } else {
              goNextStory();
            }
          }
        },
        { passive: true },
      );
    }

    document.addEventListener('keydown', (e) => {
      if (storyModal.hidden) {
        return;
      }
      if (e.key === 'Escape') {
        closeStoryModal();
      } else if (e.key === 'ArrowLeft') {
        goNextStory();
      } else if (e.key === 'ArrowRight') {
        goPrevStory();
      }
    });
  }

  const resendBtn = document.querySelector('[data-otp-resend]');
  if (resendBtn) {
    let remaining = Number(resendBtn.dataset.remaining || 0);
    if (remaining > 0) {
      const renderCountdown = () => {
        if (remaining > 0) {
          resendBtn.disabled = true;
          resendBtn.textContent = `ارسال مجدد کد (${toPersianDigits(remaining)} ثانیه)`;
        } else {
          resendBtn.disabled = false;
          resendBtn.textContent = 'ارسال مجدد کد';
        }
      };

      renderCountdown();
      const timerId = window.setInterval(() => {
        remaining -= 1;
        renderCountdown();
        if (remaining <= 0) {
          window.clearInterval(timerId);
        }
      }, 1000);
    }
  }
});
