import com.android.aapt.Resources;
import java.nio.file.Files;
import java.nio.file.Path;

/** Update both raw and compiled target SDK values in an Android protobuf manifest. */
class SetBundleTargetSdk {
    public static void main(String[] args) throws Exception {
        Path file = Path.of(args[0]);
        int target = Integer.parseInt(args[1]);
        Resources.XmlNode.Builder document = Resources.XmlNode.parseFrom(Files.readAllBytes(file)).toBuilder();
        Resources.XmlElement.Builder manifest = document.getElementBuilder();
        int changed = 0;
        for (int index = 0; index < manifest.getChildCount(); index++) {
            Resources.XmlNode.Builder node = manifest.getChildBuilder(index);
            if (!node.hasElement() || !node.getElement().getName().equals("uses-sdk")) continue;
            Resources.XmlElement.Builder sdk = node.getElementBuilder();
            for (int i = 0; i < sdk.getAttributeCount(); i++) {
                Resources.XmlAttribute.Builder attribute = sdk.getAttributeBuilder(i);
                if (attribute.getName().equals("targetSdkVersion") &&
                    attribute.getNamespaceUri().equals("http://schemas.android.com/apk/res/android")) {
                    attribute.setValue(Integer.toString(target));
                    attribute.getCompiledItemBuilder().getPrimBuilder().setIntDecimalValue(target);
                    changed++;
                }
            }
        }
        if (changed != 1) throw new IllegalStateException("Expected exactly one target SDK attribute, found " + changed);
        Files.write(file, document.build().toByteArray());
        System.out.println("Final bundle targetSdkVersion=" + target);
    }
}
