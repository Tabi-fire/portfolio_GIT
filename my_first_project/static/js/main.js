// =========================================================================
// 1. УПРАВЛЕНИЕ ВЫПАДАЮЩИМ СПИСКОМ ПРОФИЛЯ
// =========================================================================

function toggleDropdown(event) {
    if (event) event.stopPropagation();
    const dropdown = document.getElementById('profile-dropdown');
    if (dropdown) {
        dropdown.classList.toggle('show');
    }
}

document.addEventListener('click', (event) => {
    const dropdown = document.getElementById('profile-dropdown');
    const profileBtn = document.querySelector('.profile-circle-btn');
    if (dropdown && dropdown.classList.contains('show')) {
        if (!dropdown.contains(event.target) && (!profileBtn || !profileBtn.contains(event.target))) {
            dropdown.classList.remove('show');
        }
    }
});

// =========================================================================
// 2. УМНАЯ СИСТЕМА ОЦЕНИВАНИЯ (ЛАЙКИ / ДИСЛАЙКИ)
// =========================================================================

function getVoteState(videoId) {
    return localStorage.getItem(`vote_${videoId}`) || 'none';
}

function setVoteState(videoId, state) {
    if (state === 'none') {
        localStorage.removeItem(`vote_${videoId}`);
    } else {
        localStorage.setItem(`vote_${videoId}`, state);
    }
}

function updateVoteButtonsVisuals(videoId) {
    const state = getVoteState(videoId);
    const likeBtn = document.getElementById('likeBtn');
    const dislikeBtn = document.getElementById('dislikeBtn');
    
    if (!likeBtn || !dislikeBtn) return;

    // Сбрасываем активные классы перед проверкой актуального состояния
    likeBtn.classList.remove('active-vote');
    dislikeBtn.classList.remove('active-vote');

    // Назначаем класс в зависимости от того, что выбрал пользователь
    if (state === 'like') {
        likeBtn.classList.add('active-vote');
    } else if (state === 'dislike') {
        dislikeBtn.classList.add('active-vote');
    }
}

function sendVote(videoId, likeDelta, dislikeDelta) {
    fetch(`/api/vote/${videoId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ like_delta: likeDelta, dislike_delta: dislikeDelta })
    })
    .then(response => {
        if (response.status === 401) {
            toggleAuthModal(true);
            throw new Error('Неавторизованный пользователь');
        }
        return response.json();
    })
    .then(data => {
        if (data.status === 'unauthorized') {
            toggleAuthModal(true);
            return;
        }
        document.getElementById('like-count').innerText = data.likes;
        document.getElementById('dislike-count').innerText = data.dislikes;
    })
    .catch(err => console.error('Ошибка:', err));
}

function likeVideo(videoId) {
    // Проверяем авторизацию перед изменением состояния кнопок
    if (!window.isUserAuthenticated) {
        toggleAuthModal(true);
        return;
    }

    const state = getVoteState(videoId);
    let likeDelta = 0;
    let dislikeDelta = 0;

    if (state === 'like') {
        setVoteState(videoId, 'none');
        likeDelta = -1;
    } else {
        if (state === 'dislike') dislikeDelta = -1;
        setVoteState(videoId, 'like');
        likeDelta = 1;
    }
    
    updateVoteButtonsVisuals(videoId);
    sendVote(videoId, likeDelta, dislikeDelta);
}

function dislikeVideo(videoId) {
    // Проверяем авторизацию перед изменением состояния кнопок
    if (!window.isUserAuthenticated) {
        toggleAuthModal(true);
        return;
    }

    const state = getVoteState(videoId);
    let likeDelta = 0;
    let dislikeDelta = 0;

    if (state === 'dislike') {
        setVoteState(videoId, 'none');
        dislikeDelta = -1;
    } else {
        if (state === 'like') likeDelta = -1;
        setVoteState(videoId, 'dislike');
        dislikeDelta = 1;
    }

    updateVoteButtonsVisuals(videoId);
    sendVote(videoId, likeDelta, dislikeDelta);
}

// =========================================================================
// 3. ПЕРЕКЛЮЧЕНИЕ СВЕТЛОЙ / ТЕМНОЙ ТЕМЫ
// =========================================================================

function toggleTheme(event) {
    if (event) event.stopPropagation();
    const body = document.body;
    body.classList.toggle('light-theme');
    const isLight = body.classList.contains('light-theme');
    localStorage.setItem('theme', isLight ? 'light' : 'dark');
    updateThemeButton(isLight);
}

function updateThemeButton(isLight) {
    const btn = document.getElementById('theme-toggle-btn');
    if (btn) {
        // Обновляем текст кнопки
        const themeText = btn.querySelector('#theme-text');
        if (themeText) {
            themeText.innerText = isLight ? 'Светлая тема' : 'Темная тема';
        }
        
        // Обновляем иконку (луна/солнце)
        const svg = btn.querySelector('svg');
        if (svg) {
            if (isLight) {
                // Иконка солнца для светлой темы
                svg.innerHTML = `
                    <path d="M12 7c-2.76 0-5 2.24-5 5s2.24 5 5 5 5-2.24 5-5-2.24-5-5-5zM2 13h2c.55 0 1-.45 1-1s-.45-1-1-1H2c-.55 0-1 .45-1 1s.45 1 1 1zm18 0h2c.55 0 1-.45 1-1s-.45-1-1-1h-2c-.55 0-1 .45-1 1s.45 1 1 1zM11 2v2c0 .55.45 1 1 1s1-.45 1-1V2c0-.55-.45-1-1-1s-1 .45-1 1zm0 18v2c0 .55.45 1 1 1s1-.45 1-1v-2c0-.55-.45-1-1-1s-1 .45-1 1zM5.99 4.58c-.39-.39-1.03-.39-1.41 0-.39.39-.39 1.03 0 1.41l1.06 1.06c.39.39 1.03.39 1.41 0s.39-1.03 0-1.41L5.99 4.58zm12.37 12.37c-.39-.39-1.03-.39-1.41 0-.39.39-.39 1.03 0 1.41l1.06 1.06c.39.39 1.03.39 1.41 0 .39-.39.39-1.03 0-1.41l-1.06-1.06zm1.06-10.96c.39-.39.39-1.03 0-1.41-.39-.39-1.03-.39-1.41 0l-1.06 1.06c-.39.39-.39 1.03 0 1.41s1.03.39 1.41 0l1.06-1.06zM7.05 18.36c.39-.39.39-1.03 0-1.41-.39-.39-1.03-.39-1.41 0l-1.06 1.06c-.39.39-.39 1.03 0 1.41s1.03.39 1.41 0l1.06-1.06z"/>
                `;
            } else {
                // Иконка луны для темной темы
                svg.innerHTML = `
                    <path d="M9 2c-1.05 0-2.05.16-3 .46 4.06 1.27 7 5.06 7 9.54 0 4.48-2.94 8.27-7 9.54.95.3 1.95.46 3 .46 5.52 0 10-4.48 10-10S14.52 2 9 2z"/>
                `;
            }
        }
    }
}

// =========================================================================
// 4. ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ И КОММЕНТАРИИ
// =========================================================================

function escapeHtml(text) {
    if (!text) return '';
    return text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

document.addEventListener('DOMContentLoaded', () => {
    const savedTheme = localStorage.getItem('theme');
    const isLight = savedTheme === 'light';
    
    if (isLight) {
        document.body.classList.add('light-theme');
    } else {
        document.body.classList.remove('light-theme');
    }
    updateThemeButton(isLight);

    const watchContainer = document.querySelector('.watch-container');
    if (watchContainer) {
        const videoId = watchContainer.getAttribute('data-id');
        if (videoId) {
            updateVoteButtonsVisuals(videoId);
            loadComments(videoId);
        }
    }
});

function submitComment(event, videoId) {
    event.preventDefault();
    const input = document.getElementById('comment-input');
    const text = input.value;

    fetch(`/api/comment/${videoId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: text })
    })
    .then(() => {
        input.value = '';
        loadComments(videoId);
    });
}

function loadComments(videoId) {
    const sort = document.getElementById('comment-sort-select').value;
    fetch(`/api/comments/${videoId}?sort=${sort}`)
    .then(res => res.json())
    .then(comments => {
        const list = document.getElementById('comments-list');
        list.innerHTML = '';
        comments.forEach(c => {
            list.innerHTML += `
                <div class="comment-item">
                    <strong>${escapeHtml(c.author)}</strong> <small>${c.timestamp}</small>
                    <p>${escapeHtml(c.text)}</p>
                </div>`;
        });
    });
}

// =========================================================================
// 5. ДИНАМИЧЕСКАЯ ПОДПИСКА (AJAX)
// =========================================================================

function toggleSubscription(channelName) {
    fetch(`/api/subscribe/${channelName}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
    })
    .then(res => res.json())
    .then(data => {
        if(data.status === 'success') {
            const subBtn = document.getElementById('subBtn');
            const subCountVal = document.getElementById('sub-count-val');
            
            // Обновляем количество подписчиков
            if (subCountVal) {
                subCountVal.innerText = data.sub_count;
            }
            
            // Динамически меняем внешний вид кнопки
            if (subBtn) {
                if (data.action === 'subscribed') {
                    subBtn.innerText = 'Вы подписаны';
                    subBtn.style.backgroundColor = 'var(--border-color)';
                    subBtn.style.color = 'var(--text-main)';
                } else {
                    subBtn.innerText = 'Подписаться';
                    subBtn.style.backgroundColor = '#ff0000';
                    subBtn.style.color = '#ffffff';
                }
            }
        } else {
            alert(data.message || 'Ошибка подписки');
        }
    })
    .catch(err => console.error('Ошибка:', err));
}

// Функция отображения всплывающего уведомления
function showToast(message, duration = 4000) {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = 'toast-message';
    toast.innerText = message;

    container.appendChild(toast);

    // Плавно убираем уведомление по истечении времени
    setTimeout(() => {
        toast.classList.add('fade-out');
        toast.addEventListener('animationend', () => {
            toast.remove();
        });
    }, duration);
}

document.addEventListener('DOMContentLoaded', () => {
    // Находим формы авторизации и регистрации
    const loginForm = document.querySelector('form[action*="login"]');
    const registerForm = document.querySelector('form[action*="register"]');

    const handleFormSubmit = async (e, url) => {
        e.preventDefault();
        const formData = new FormData(e.target);
        const username = formData.get('username').trim();

        // Проверка длины имени пользователя на фронтенде (минимум 3 символа)
        if (username.length < 3) {
            showToast('Имя пользователя должно быть не короче 3 символов!');
            return;
        }

        try {
            const response = await fetch(url, {
                method: 'POST',
                body: formData
            });

            const result = await response.json();

            if (response.ok) {
                // Если всё успешно, перенаправляем пользователя
                window.location.href = result.redirect_url;
            } else {
                // Если сервер вернул ошибку, показываем её во всплывающем меню
                showToast(result.error);
            }
        } catch (error) {
            showToast('Произошла ошибка при отправке данных.');
        }
    };

    if (loginForm) {
        loginForm.addEventListener('submit', (e) => handleFormSubmit(e, '/login'));
    }

    if (registerForm) {
        registerForm.addEventListener('submit', (e) => handleFormSubmit(e, '/register'));
    }
});

// Функция для открытия/закрытия меню по клику на троеточие
function toggleContextDropdown(event, menuId) {
    event.stopPropagation(); // Останавливаем всплытие, чтобы окно сразу не закрылось
    
    // Закрываем все другие открытые контекстные меню, кроме текущего
    document.querySelectorAll('.context-dropdown-menu').forEach(menu => {
        if (menu.id !== menuId) {
            menu.classList.remove('show');
        }
    });
    
    // Переключаем видимость текущего меню
    const currentMenu = document.getElementById(menuId);
    if (currentMenu) {
        currentMenu.classList.toggle('show');
    }
}

// Закрытие контекстного меню при клике в любую точку экрана
document.addEventListener('click', function() {
    document.querySelectorAll('.context-dropdown-menu').forEach(menu => {
        menu.classList.remove('show');
    });
});

// Функция отправки запроса на удаление видео навсегда
function deleteVideoForever(videoId) {
    // Дополнительное подтверждение, так как действие необратимо
    const confirmFirst = confirm("Вы уверены, что хотите удалить это видео НАВСЕГДА? Восстановить его будет невозможно.");
    if (!confirmFirst) return;
    
    const confirmSecond = confirm("ВНИМАНИЕ: Все комментарии, лайки и просмотры этого видео также будут удалены. Продолжить?");
    if (!confirmSecond) return;

    // Отправляем POST запрос на сервер через fetch API
    fetch(`/api/delete_video/${videoId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            alert(data.message);
            // Перезагружаем страницу студии, чтобы обновить списки и счетчики аналитики
            window.location.reload();
        } else {
            alert("Ошибка: " + data.message);
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert("Произошла ошибка при попытке удаления видео.");
    });
}

// Открытие окна редактирования
function openEditModal(videoId, btnElement) {
    // Получаем текущие данные из атрибутов кнопки
    const title = btnElement.getAttribute('data-title');
    const desc = btnElement.getAttribute('data-desc');
    const tags = btnElement.getAttribute('data-tags');

    // Заполняем форму
    document.getElementById('edit-video-id').value = videoId;
    document.getElementById('edit-title').value = title;
    // Если описание или теги отсутствуют (None), оставляем пустоту
    document.getElementById('edit-desc').value = (desc && desc !== 'None') ? desc : '';
    document.getElementById('edit-tags').value = (tags && tags !== 'None') ? tags : '';

    // Показываем модальное окно
    document.getElementById('edit-modal-overlay').classList.add('active');
    
    // Закрываем контекстное меню
    document.querySelectorAll('.context-dropdown-menu').forEach(menu => {
        menu.classList.remove('show');
    });
}

// Закрытие окна редактирования
function closeEditModal() {
    document.getElementById('edit-modal-overlay').classList.remove('active');
}

// Закрытие окна редактирования по клику на фон
document.getElementById('edit-modal-overlay').addEventListener('click', function(e) {
    if (e.target === this) {
        closeEditModal();
    }
});

// Отправка данных на сервер
function submitEditVideo() {
    const videoId = document.getElementById('edit-video-id').value;
    const title = document.getElementById('edit-title').value;
    const desc = document.getElementById('edit-desc').value;
    const tags = document.getElementById('edit-tags').value;

    const submitBtn = document.getElementById('btn-modal-edit-submit');
    
    if (!title.trim()) {
        alert("Название видео не может быть пустым!");
        return;
    }

    submitBtn.disabled = true;
    submitBtn.innerText = "Сохранение...";

    fetch(`/api/edit_video/${videoId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ 
            title: title, 
            description: desc, 
            tags: tags 
        })
    })
    .then(response => response.json())
    .then(data => {
        submitBtn.disabled = false;
        submitBtn.innerText = "Сохранить";
        
        if (data.status === 'success') {
            closeEditModal();
            window.location.reload(); // Перезагружаем для отображения новых данных
        } else {
            alert("Ошибка: " + data.message);
        }
    })
    .catch(error => {
        submitBtn.disabled = false;
        submitBtn.innerText = "Сохранить";
        console.error('Error:', error);
        alert("Произошла ошибка сети при попытке сохранения.");
    });
}