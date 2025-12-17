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
 CREATE TABLE `document` (
  `document_id` int NOT NULL AUTO_INCREMENT,
  `collection_id` int NOT NULL,
  `title` varchar(255) DEFAULT NULL,
  `content` text CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci,
  `create_date` date NOT NULL,
  `source_id` int DEFAULT NULL,
  `category_id` int DEFAULT NULL,
  `org_id` int DEFAULT NULL,
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`document_id`),
  KEY `collection_id` (`collection_id`),
  KEY `source_id` (`source_id`),
  KEY `category_id` (`category_id`),
  KEY `fk_document_org` (`org_id`),
  FULLTEXT KEY `ft_document_content` (`content`),
  CONSTRAINT `document_ibfk_1` FOREIGN KEY (`collection_id`) REFERENCES `collection` (`collection_id`),
  CONSTRAINT `document_ibfk_2` FOREIGN KEY (`source_id`) REFERENCES `source` (`source_id`),
  CONSTRAINT `document_ibfk_3` FOREIGN KEY (`category_id`) REFERENCES `category` (`category_id`),
  CONSTRAINT `fk_document_org` FOREIGN KEY (`org_id`) REFERENCES `organization` (`org_id`) ON DELETE SET NULL ON UPDATE CASCADE
);

-- 作者表（独立作者表）
CREATE TABLE `author` (
  `author_id` int NOT NULL AUTO_INCREMENT,
  `author_name` varchar(255) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `position` varchar(100) COLLATE utf8mb4_general_ci DEFAULT NULL,
  `remark` varchar(255) COLLATE utf8mb4_general_ci DEFAULT NULL,
  PRIMARY KEY (`author_id`)
);

-- 注释表
CREATE TABLE `annotation` (
  `note_id` int NOT NULL AUTO_INCREMENT,
  `document_id` int NOT NULL,
  `note_content` varchar(500) COLLATE utf8mb4_unicode_ci NOT NULL,
  `note_position` int DEFAULT '0',
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  `user_id` int DEFAULT NULL COMMENT '?û?ID',
  PRIMARY KEY (`note_id`),
  KEY `document_id` (`document_id`),
  KEY `idx_user_id` (`user_id`),
  FULLTEXT KEY `ft_annotation_note` (`note_content`),
  CONSTRAINT `annotation_ibfk_1` FOREIGN KEY (`document_id`) REFERENCES `document` (`document_id`)
);S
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
 CREATE TABLE `category` (
  `category_id` int NOT NULL AUTO_INCREMENT,
  `category_name` varchar(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `category_code` varchar(32) DEFAULT NULL,
  PRIMARY KEY (`category_id`),
  UNIQUE KEY `category_name` (`category_name`)
 ) ;S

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
 CREATE TABLE `operation_log` (
  `log_id` int NOT NULL AUTO_INCREMENT,
  `document_id` int DEFAULT NULL,
  `user_id` int DEFAULT NULL,
  `operation_type` varchar(50) NOT NULL,
  `operation_time` datetime DEFAULT CURRENT_TIMESTAMP,
  `operation_desc` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `title` varchar(255) DEFAULT NULL,
  `username` varchar(50) DEFAULT NULL,
  PRIMARY KEY (`log_id`),
  KEY `document_id` (`document_id`),
  KEY `user_id` (`user_id`)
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
