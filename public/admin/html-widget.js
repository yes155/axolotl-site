/*
 * "html" widget for Decap CMS: a WordPress-style visual editor (TinyMCE) that
 * reads and writes the article body as plain HTML, exactly as the site builds it.
 * Article bodies contain tables, FAQ accordions and callout boxes that a
 * Markdown editor would damage, so the body is kept as HTML.
 */
(function () {
  var createClass = window.createClass;
  var h = window.h;

  var HtmlControl = createClass({
    componentDidMount: function () {
      var self = this;
      this.editorId = "mce-" + Math.random().toString(36).slice(2);
      this.textarea.id = this.editorId;
      window.tinymce.init({
        selector: "#" + this.editorId,
        height: 640,
        menubar: "edit insert format table",
        plugins: "lists link table code image autoresize searchreplace wordcount",
        toolbar:
          "undo redo | blocks | bold italic | bullist numlist | link table image | removeformat | code",
        block_formats: "Paragraph=p; Heading 2=h2; Heading 3=h3; Heading 4=h4",
        // Keep every tag and attribute the site relies on (details, section, div.role-note ...).
        valid_elements: "*[*]",
        extended_valid_elements: "details[class],summary,section[class],div[class]",
        verify_html: false,
        convert_urls: false,
        relative_urls: false,
        entity_encoding: "raw",
        table_appearance_options: false,
        table_default_attributes: {},
        table_default_styles: {},
        content_style:
          "body{font-family:Georgia,serif;font-size:17px;line-height:1.6;max-width:760px;margin:1rem auto}" +
          "table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:.4em .6em}" +
          "details{border:1px solid #ddd;padding:.5em;margin:.5em 0}.role-note,.references-box{background:#f3f7f6;padding:.75em;margin:1em 0}",
        setup: function (editor) {
          self.editor = editor;
          editor.on("init", function () {
            editor.setContent(self.props.value || "");
          });
          editor.on("Change Undo Redo", function () {
            self.props.onChange(editor.getContent());
          });
          editor.on("blur", function () {
            self.props.onChange(editor.getContent());
          });
        },
      });
    },
    componentWillUnmount: function () {
      if (this.editor) {
        this.editor.remove();
        this.editor = null;
      }
    },
    // TinyMCE owns the editing surface; React must not re-render it.
    shouldComponentUpdate: function () {
      return false;
    },
    render: function () {
      var self = this;
      return h("div", { className: this.props.classNameWrapper },
        h("textarea", {
          defaultValue: this.props.value || "",
          ref: function (el) { self.textarea = el; },
        })
      );
    },
  });

  var HtmlPreview = createClass({
    render: function () {
      return h("div", { dangerouslySetInnerHTML: { __html: this.props.value || "" } });
    },
  });

  window.CMS.registerWidget("html", HtmlControl, HtmlPreview);
})();
