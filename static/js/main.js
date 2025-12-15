// ----------------- 删除文书 -----------------
function deleteDocument(docId){
    if(!confirm('确定要删除这条文书吗？')) return;

    axios.delete(`/delete_document/${docId}`)
        .then(res => {
            alert('删除成功');
            const row = document.getElementById(`doc-${docId}`);
            if(row) row.remove();
        })
        .catch(err => {
            console.error(err);
            alert('删除失败');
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
function submitForm(formId, postUrl, redirectUrl) {
    const form = document.getElementById(formId);
    form.addEventListener('submit', function(e) {
        e.preventDefault(); // 阻止默认表单提交

        const formData = new FormData(form);

        axios.post(postUrl, formData)
            .then(response => {
                if (response.data && response.data.status === 'success') {
                    alert('操作成功');
                    window.location.href = redirectUrl;
                } else {
                    alert('操作失败: ' + (response.data && response.data.msg ? response.data.msg : '未知错误'));
                }
            })
            .catch(err => {
                console.error(err);
                alert('网络或服务器错误，请查看控制台');
            });
    });
}
// 绘制可视化统计
axios.get('/stats').then(res => {
    const category = res.data.category;
    const collection = res.data.collection;

    // 1. 文书类型占比饼图
    new Chart(document.getElementById('categoryChart'), {
        type: 'pie',
        data: {
            labels: category.map(c => c.category_name),
            datasets: [{
                data: category.map(c => c.count),
                backgroundColor: category.map(() => `hsl(${Math.random()*360}, 70%, 70%)`)
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: { position: 'bottom' }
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
            plugins: { legend: { position: 'bottom' } },
            scales: { x: { stacked: true }, y: { stacked: true } }
        }
    });
});

