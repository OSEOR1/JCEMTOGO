// Bons Plans & ZenCard: poster viewer (arrows, keyboard) and the ZenCard window.

var lbIndex = -1;

function bpPosters() {
  return Array.prototype.slice.call(document.querySelectorAll('.bp-card[data-image]'));
}

function bpLock(locked) {
  document.body.style.overflow = locked ? 'hidden' : '';
}

function showLb() {
  var posters = bpPosters();
  var card = posters[lbIndex];
  if (!card) return;
  document.getElementById('lb-img').src = card.dataset.image;
  document.getElementById('lb-img').alt = card.dataset.title;
  document.getElementById('lb-title').innerText = card.dataset.title;
  document.getElementById('lb-count').innerText = (lbIndex + 1) + ' / ' + posters.length;
  var many = posters.length > 1 ? '' : 'none';
  document.querySelector('.lb-nav--prev').style.display = many;
  document.querySelector('.lb-nav--next').style.display = many;
}

function openAffiche(index) {
  lbIndex = index;
  showLb();
  document.getElementById('lb-modal').style.display = 'flex';
  bpLock(true);
}

function moveLb(step) {
  var n = bpPosters().length;
  if (!n || lbIndex < 0) return;
  lbIndex = (lbIndex + step + n) % n;
  showLb();
}

function closeLb() {
  lbIndex = -1;
  document.getElementById('lb-modal').style.display = 'none';
  bpLock(false);
}

function openZencard() {
  document.getElementById('zencard-modal').style.display = 'flex';
  bpLock(true);
}

function closeZencard() {
  document.getElementById('zencard-modal').style.display = 'none';
  bpLock(false);
}

document.addEventListener('keydown', function (e) {
  if (e.key === 'Escape') {
    closeLb();
    closeZencard();
  } else if (lbIndex >= 0 && e.key === 'ArrowRight') {
    moveLb(1);
  } else if (lbIndex >= 0 && e.key === 'ArrowLeft') {
    moveLb(-1);
  }
});
