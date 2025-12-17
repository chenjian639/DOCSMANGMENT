// ----------------- 删除文书 -----------------
function deleteDocument(docId){
    if(!confirm('确定要删除这条文书吗？')) return;

    axios.delete(`/delete_document/${docId}`)
        .then(res => {
            showSuccessMessage('删除成功', '文书已删除');
            const row = document.getElementById(`doc-${docId}`);
            if(row) row.remove();
        })
        .catch(err => {
            console.error(err);
            showErrorMessage('删除失败', err?.response?.data?.msg || '请稍后重试');
        });
}

// 初始化 - 页面加载完成后
document.addEventListener('DOMContentLoaded', function() {
    // 自动调整 textarea 高度
    const textareas = document.querySelectorAll('textarea');
    textareas.forEach(textarea => {
        // 初始高度调整
        adjustTextareaHeight(textarea);
        
        // 监听输入事件
        textarea.addEventListener('input', function() {
            adjustTextareaHeight(this);
        });
        
        // 监听回车键
        textarea.addEventListener('keydown', function(e) {
            if(e.key === 'Enter') {
                setTimeout(() => {
                    adjustTextareaHeight(this);
                }, 0);
            }
        });
    });
});

// 自动调整textarea高度
function adjustTextareaHeight(textarea) {
    textarea.style.height = 'auto';
    const newHeight = Math.max(60, textarea.scrollHeight);
    textarea.style.height = newHeight + 'px';
}

// 通用提交表单函数
// 更新现有的 submitForm 函数或添加新函数
function submitForm(formId, actionUrl, redirectUrl, successCallback, errorCallback) {
    const form = document.getElementById(formId);
    const formData = new FormData(form);
    
    axios.post(actionUrl, formData)
        .then(function(response) {
            if (response.data.success) {
                if (successCallback) {
                    successCallback();
                } else {
                    // 默认行为：显示成功消息并跳转
                    showSuccessMessage('操作成功！', response.data.message || '操作完成');
                    setTimeout(function() {
                        window.location.href = redirectUrl;
                    }, 1500);
                }
            } else {
                alert('操作失败: ' + (response.data.message || '未知错误'));
                if (errorCallback) errorCallback();
            }
        })
        .catch(function(error) {
            console.error('提交错误:', error);
            alert('提交过程中发生错误，请稍后重试');
            if (errorCallback) errorCallback();
        });
}

// 辅助函数：显示成功消息
function showSuccessMessage(title, message) {
    createToast(title, message, 'success');
}

function showErrorMessage(title, message) {
    createToast(title, message, 'error');
}

function createToast(title, message, type) {
    const containerId = 'toast-container';
    let container = document.getElementById(containerId);
    if (!container) {
        container = document.createElement('div');
        container.id = containerId;
        container.style.position = 'fixed';
        container.style.top = '18px';
        // 顶部居中
        container.style.left = '50%';
        container.style.right = 'auto';
        container.style.transform = 'translateX(-50%)';
        container.style.display = 'flex';
        container.style.flexDirection = 'column';
        container.style.alignItems = 'center';
        container.style.zIndex = 9999;
        document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = 'toast ' + (type === 'error' ? 'toast-error' : 'toast-success');
    toast.style.marginBottom = '8px';
    toast.style.minWidth = '220px';
    toast.style.padding = '12px 14px';
    toast.style.borderRadius = '8px';
    toast.style.boxShadow = '0 8px 24px rgba(0,0,0,0.2)';
    toast.style.color = '#fff';
    toast.style.fontSize = '13px';
    toast.style.opacity = '0';
    toast.style.transition = 'opacity 220ms ease, transform 220ms ease';
    toast.innerHTML = `<strong style="display:block;margin-bottom:4px;">${title}</strong><div style="opacity:0.92;">${message || ''}</div>`;
    container.appendChild(toast);

    // show
    requestAnimationFrame(() => {
        toast.style.opacity = '1';
        toast.style.transform = 'translateY(0)';
    });

    // 自动消失
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateY(-6px)';
        setTimeout(() => { toast.remove(); }, 260);
    }, 1600);
}
// 绘制可视化统计
axios.get('/stats').then(res => {
    const category = res.data.category;
    const collection = res.data.collection;

    // 1. 文书类型占比饼图
    new Chart(document.getElementById('categoryChart'), {
        type: 'pie',
        data: {
            // labels exist for data mapping but will be hidden
            labels: category.map(c => c.category_name),
            datasets: [{
                data: category.map(c => c.count),
                backgroundColor: category.map(() => `hsl(${Math.random()*360}, 70%, 70%)`)
            }]
        },
        options: {
            responsive: true,
            plugins: {
                // 不显示图例与提示文字
                legend: { display: false },
                tooltip: { enabled: false }
            }
        }
    });

    // 2. 收藏-类型分布堆叠柱状图
    const collections = {};
    collection.forEach(c => {
        if(!collections[c.collection_name]) collections[c.collection_name] = {};
        collections[c.collection_name][c.category_name] = c.count;
    });

    const labels = Object.keys(collections);
    const categoryNames = [...new Set(collection.map(c => c.category_name))];
    const datasets = categoryNames.map(catName => ({
        label: catName,
        data: labels.map(col => collections[col][catName] || 0),
        backgroundColor: `hsl(${Math.random()*360}, 70%, 70%)`
    }));

    new Chart(document.getElementById('collectionChart'), {
        type: 'bar',
        data: { labels, datasets },
        options: {
            responsive: true,
            plugins: {
                legend: { display: false },
                tooltip: { enabled: false }
            },
            scales: {
                x: { stacked: true, ticks: { display: false }, grid: { display: false } },
                y: { stacked: true, ticks: { display: false }, grid: { display: false } }
            }
        }
    });
});

