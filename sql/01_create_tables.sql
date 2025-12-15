-- 01_create_tables.sql
CREATE DATABASE IF NOT EXISTS yongtai_docs DEFAULT CHARSET=utf8mb4;
USE yongtai_docs;

-- 收藏表
CREATE TABLE collection (
    collection_id INT AUTO_INCREMENT PRIMARY KEY,
    collection_name VARCHAR(100) NOT NULL,
    description VARCHAR(255),
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 文书内容表
CREATE TABLE document (
    document_id INT AUTO_INCREMENT PRIMARY KEY,
    collection_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    create_date DATE NOT NULL,
    source_id INT,
    category_id INT,
    org_id INT,
    status TINYINT(1) DEFAULT 1,
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (collection_id) REFERENCES collection(collection_id),
    FOREIGN KEY (source_id) REFERENCES source(source_id),
    FOREIGN KEY (category_id) REFERENCES category(category_id),
    FOREIGN KEY (org_id) REFERENCES organization(org_id)
);

-- 作者表
CREATE TABLE author (
    author_id INT AUTO_INCREMENT PRIMARY KEY,
    author_name VARCHAR(100) NOT NULL,
    position VARCHAR(100),
    remark VARCHAR(255)
);

-- 文书-作者中间表
CREATE TABLE document_author (
    doc_author_id INT AUTO_INCREMENT PRIMARY KEY,
    document_id INT NOT NULL,
    author_id INT NOT NULL,
    FOREIGN KEY (document_id) REFERENCES document(document_id),
    FOREIGN KEY (author_id) REFERENCES author(author_id)
);

-- 注释表
CREATE TABLE annotation (
    note_id INT AUTO_INCREMENT PRIMARY KEY,
    document_id INT NOT NULL,
    note_content VARCHAR(500) NOT NULL,
    note_position VARCHAR(100) NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (document_id) REFERENCES document(document_id)
);

-- 图像表
CREATE TABLE image (
    image_id INT AUTO_INCREMENT PRIMARY KEY,
    document_id INT NOT NULL,
    image_url VARCHAR(255) NOT NULL,
    image_desc VARCHAR(255),
    upload_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (document_id) REFERENCES document(document_id)
);

-- 文书来源表
CREATE TABLE source (
    source_id INT AUTO_INCREMENT PRIMARY KEY,
    source_name VARCHAR(100) NOT NULL UNIQUE,
    source_desc VARCHAR(255)
);

-- 文书类别表
CREATE TABLE category (
    category_id INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(100) NOT NULL UNIQUE,
    category_code VARCHAR(20) NOT NULL UNIQUE
);

-- 保管机构表
CREATE TABLE organization (
    org_id INT AUTO_INCREMENT PRIMARY KEY,
    org_name VARCHAR(100) NOT NULL UNIQUE,
    org_address VARCHAR(255),
    contact VARCHAR(50),
    phone VARCHAR(20)
);

-- 用户表
CREATE TABLE user (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    real_name VARCHAR(50) NOT NULL DEFAULT '',
    role VARCHAR(50) NOT NULL DEFAULT 'user',
    status TINYINT(1) DEFAULT 1
);

-- 操作日志表
CREATE TABLE operation_log (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    document_id INT NOT NULL,
    user_id INT NOT NULL,
    operation_type VARCHAR(50) NOT NULL,
    operation_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    operation_desc VARCHAR(255),
    FOREIGN KEY (document_id) REFERENCES document(document_id),
    FOREIGN KEY (user_id) REFERENCES user(user_id)
);

ALTER TABLE collection CONVERT TO CHARACTER SET utf8mb4;
ALTER TABLE document CONVERT TO CHARACTER SET utf8mb4;
ALTER TABLE author CONVERT TO CHARACTER SET utf8mb4;
ALTER TABLE document_author CONVERT TO CHARACTER SET utf8mb4;
ALTER TABLE annotation CONVERT TO CHARACTER SET utf8mb4;
ALTER TABLE image CONVERT TO CHARACTER SET utf8mb4;
ALTER TABLE source CONVERT TO CHARACTER SET utf8mb4;
ALTER TABLE category CONVERT TO CHARACTER SET utf8mb4;
ALTER TABLE organization CONVERT TO CHARACTER SET utf8mb4;
ALTER TABLE user CONVERT TO CHARACTER SET utf8mb4;
ALTER TABLE annotation MODIFY note_position INT DEFAULT 0;
ALTER TABLE operation_log MODIFY operation_desc VARCHAR(255) CHARACTER SET utf8mb4;
ALTER TABLE operation_log CONVERT TO CHARACTER SET utf8mb4;
