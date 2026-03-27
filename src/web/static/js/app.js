/**
 * 小红书智能浏览 Agent 前端应用
 */

class XHSAgent {
    constructor() {
        this.ws = null;
        this.clientId = this.generateClientId();
        this.isConnected = false;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        
        this.init();
    }
    
    generateClientId() {
        return 'client_' + Math.random().toString(36).substr(2, 9);
    }
    
    init() {
        this.messagesEl = document.getElementById('messages');
        this.statusIndicator = document.getElementById('status-indicator');
        this.statusText = document.getElementById('status-text');
        this.userInput = document.getElementById('user-input');
        this.sendBtn = document.getElementById('send-btn');
        
        this.bindEvents();
        this.connect();
    }
    
    bindEvents() {
        // 发送按钮
        this.sendBtn.addEventListener('click', () => this.sendMessage());
        
        // Enter 发送（Shift+Enter 换行）
        this.userInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });
        
        // 自动调整输入框高度
        this.userInput.addEventListener('input', () => {
            this.userInput.style.height = 'auto';
            this.userInput.style.height = this.userInput.scrollHeight + 'px';
        });
    }
    
    connect() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/chat/ws/${this.clientId}`;
        
        this.updateStatus('正在连接...', true);
        
        this.ws = new WebSocket(wsUrl);
        
        this.ws.onopen = () => {
            this.isConnected = true;
            this.reconnectAttempts = 0;
            this.updateStatus('已连接', false);
        };
        
        this.ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.handleMessage(data);
        };
        
        this.ws.onclose = () => {
            this.isConnected = false;
            this.updateStatus('连接已断开', false);
            this.attemptReconnect();
        };
        
        this.ws.onerror = (error) => {
            console.error('WebSocket error:', error);
            this.updateStatus('连接错误', false);
        };
    }
    
    attemptReconnect() {
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
            this.reconnectAttempts++;
            this.updateStatus(`正在重连 (${this.reconnectAttempts}/${this.maxReconnectAttempts})...`, true);
            setTimeout(() => this.connect(), 2000);
        } else {
            this.addMessage('system', '连接失败，请刷新页面重试');
        }
    }
    
    sendMessage() {
        const message = this.userInput.value.trim();
        if (!message || !this.isConnected) return;
        
        // 显示用户消息
        this.addMessage('user', message);
        
        // 发送到服务器
        this.ws.send(message);
        
        // 清空输入框
        this.userInput.value = '';
        this.userInput.style.height = 'auto';
    }
    
    handleMessage(data) {
        const { status, message, data: resultData, error } = data;
        
        // 更新状态指示器
        if (status !== 'completed' && status !== 'failed') {
            this.updateStatus(message, true);
        } else {
            this.updateStatus('', false);
        }
        
        // 处理完成/失败状态
        if (status === 'completed') {
            this.displayResult(resultData);
        } else if (status === 'failed') {
            this.addMessage('error', message + (error ? '\n\n' + error : ''));
        }
    }
    
    displayResult(data) {
        // 后端返回格式: { result: {...}, formatted: "..." }
        let resultData = data.result || data;
        
        // 如果有 formatted 文本，优先使用
        if (data.formatted) {
            this.addMessage('assistant', data.formatted.replace(/\n/g, '<br>').replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>'), true);
            return;
        }
        
        // 检查是否有错误
        if (resultData.success === false && resultData.error) {
            this.addMessage('error', resultData.error);
            return;
        }
        
        // 尝试根据 result 字段判断类型
        let html = '';
        if (resultData.title && resultData.content !== undefined) {
            // 帖子结果
            html = this.renderPostResult(resultData);
        } else if (resultData.nickname && resultData.notes) {
            // 账号结果
            html = this.renderAccountResult(resultData);
        } else if (resultData.results && Array.isArray(resultData.results)) {
            // 搜索结果
            html = this.renderSearchResult(resultData);
        } else {
            this.addMessage('assistant', '任务完成');
            return;
        }
        
        this.addMessage('assistant', html, true);
    }
    
    renderPostResult(data) {
        return `
            <div class="result-card">
                <h3>📝 帖子信息</h3>
                <div class="result-item">
                    <span class="result-label">标题</span>
                    <span class="result-value">${this.escapeHtml(data.title)}</span>
                </div>
                <div class="result-item">
                    <span class="result-label">正文</span>
                    <span class="result-value">${this.escapeHtml(data.content)}</span>
                </div>
                <div class="stats">
                    <div class="stat-item">
                        <span class="stat-icon">❤️</span>
                        <span>${data.likes}</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-icon">⭐</span>
                        <span>${data.collects}</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-icon">💬</span>
                        <span>${data.comments}</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-icon">🖼️</span>
                        <span>${data.image_count} 张图片</span>
                    </div>
                </div>
                <div class="result-item">
                    <span class="result-label">发布时间</span>
                    <span class="result-value">${data.publish_time}</span>
                </div>
                <div class="result-item">
                    <span class="result-label">来源</span>
                    <a class="result-link" href="${this.escapeHtml(data.source_url)}" target="_blank">查看原帖</a>
                </div>
            </div>
        `;
    }
    
    renderAccountResult(data) {
        // 后端字段: nickname, description, fans_count, follow_count, liked_count, notes[{title, link, likes}]
        let notesHtml = (data.notes || []).map(note => `
            <div class="result-item">
                <span class="result-value">${this.escapeHtml(note.title || '无标题')}</span>
                <span style="color: var(--text-secondary); margin-left: 8px;">❤️ ${note.likes || 0}</span>
                ${note.link ? `<a class="result-link" href="${this.escapeHtml(note.link)}" target="_blank">查看</a>` : ''}
            </div>
        `).join('');
        
        return `
            <div class="result-card">
                <h3>👤 账号信息</h3>
                <div class="result-item">
                    <span class="result-label">昵称</span>
                    <span class="result-value">${this.escapeHtml(data.nickname || '未知')}</span>
                </div>
                <div class="result-item">
                    <span class="result-label">简介</span>
                    <span class="result-value">${this.escapeHtml(data.description || '暂无简介')}</span>
                </div>
                <div class="stats">
                    <div class="stat-item">
                        <span class="stat-icon">👥</span>
                        <span>粉丝 ${data.fans_count || 0}</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-icon">➕</span>
                        <span>关注 ${data.follow_count || 0}</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-icon">❤️</span>
                        <span>获赞 ${data.liked_count || 0}</span>
                    </div>
                </div>
                ${notesHtml ? `<h4 style="margin-top: 12px; color: var(--text-secondary);">笔记列表</h4>${notesHtml}` : ''}
                <div class="result-item">
                    <span class="result-label">来源</span>
                    <a class="result-link" href="${this.escapeHtml(data.source_url)}" target="_blank">查看主页</a>
                </div>
            </div>
        `;
    }
    
    renderSearchResult(data) {
        // 后端字段: keyword, results[{title, author, link, likes}]
        let resultsHtml = (data.results || []).map((result, index) => `
            <div class="result-item">
                <span class="result-label">${index + 1}.</span>
                <span class="result-value">${this.escapeHtml(result.title || '无标题')}</span>
                <span style="color: var(--text-secondary); margin-left: 8px;">${result.author || '未知作者'} · ❤️ ${result.likes || 0}</span>
                ${result.link ? `<a class="result-link" href="${this.escapeHtml(result.link)}" target="_blank" style="margin-left: auto;">查看</a>` : ''}
            </div>
        `).join('');
        
        return `
            <div class="result-card">
                <h3>🔍 搜索结果：${this.escapeHtml(data.keyword || '')}</h3>
                ${resultsHtml || '<p>未找到相关内容</p>'}
                <div class="result-item">
                    <span class="result-label">来源</span>
                    <a class="result-link" href="${this.escapeHtml(data.source_url)}" target="_blank">查看搜索页</a>
                </div>
            </div>
        `;
    }
    
    addMessage(type, content, isHtml = false) {
        const messageEl = document.createElement('div');
        messageEl.className = `message ${type}`;
        
        const contentEl = document.createElement('div');
        contentEl.className = 'message-content';
        
        if (isHtml) {
            contentEl.innerHTML = content;
        } else {
            contentEl.textContent = content;
        }
        
        messageEl.appendChild(contentEl);
        this.messagesEl.appendChild(messageEl);
        
        // 滚动到底部
        this.messagesEl.scrollTop = this.messagesEl.scrollHeight;
    }
    
    updateStatus(text, show) {
        if (show && text) {
            this.statusIndicator.classList.remove('hidden');
            this.statusText.textContent = text;
        } else {
            this.statusIndicator.classList.add('hidden');
        }
    }
    
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// 初始化应用
document.addEventListener('DOMContentLoaded', () => {
    window.agent = new XHSAgent();
});
